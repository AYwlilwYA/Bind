#include "selfhost_ir.hpp"
#include "checked_ir_v5.hpp"
#include "semantic_int.hpp"
#include "frontend_detail.hpp" // generic JSON transport limits only
#include <algorithm>
#include <array>
#include <deque>
#include <limits>
#include <optional>
#include <set>
#include <tuple>

namespace bind {
namespace {
constexpr size_t MAX_FUNCTIONS=4096,MAX_LOCALS=4096,MAX_FN_CODE=20000,
                 MAX_TOTAL_CODE=200000,MAX_STACK=16384,MAX_STATE_CELLS=4'000'000,
                 MAX_ANALYSIS_WORK=200'000'000;
void ir(bool condition,const std::string& message,const std::string& path){
    if(!condition)throw Error("E_IR",message,path);
}
void resource(bool condition,const std::string& message,const std::string& path){
    if(!condition)throw Error("E_RESOURCE",message,path);
}
void fields(const Json& j,std::initializer_list<std::string_view> mandatory,
            const std::string& p){
    ir(j.is_object(),"expected object",p);
    ir(j.as_object().size()==mandatory.size(),"unexpected or missing descriptor field",p);
    for(auto k:mandatory)ir(j.contains(k),"missing "+std::string(k),p);
}
void fieldset(const Json& j,const std::set<std::string,std::less<>>& mandatory,
              const std::string& p){
    ir(j.is_object()&&j.as_object().size()==mandatory.size(),"unexpected or missing instruction field",p);
    for(auto& k:mandatory)ir(j.contains(k),"missing "+k,p);
}
const Json::Array& array(const Json& j,const std::string& p){
    ir(j.is_array(),"expected array",p);return j.as_array();
}
const std::string& string(const Json& j,const std::string& p){
    ir(j.is_text(),"expected text",p);return j.as_text();
}
std::string identifier(const Json& j,const std::string& p){
    auto& text=string(j,p);ir(!text.empty(),"empty stable ID",p);
    resource(text.size()<=4096,"stable identity too large",p);return text;
}
int64_t integer(const Json& j,const std::string& p){
    ir(j.is_int(),"expected exact integer",p);return j.as_int();
}
int32_t i32(const Json& j,const std::string& p){
    auto n=integer(j,p);ir(n>=INT32_MIN&&n<=INT32_MAX,"integer outside instruction range",p);return int32_t(n);
}
uint32_t index(const Json& j,size_t limit,const std::string& p){
    auto n=integer(j,p);ir(n>=0&&uint64_t(n)<limit,"index outside descriptor range",p);return uint32_t(n);
}
std::vector<std::string> ids(const Json& j,const std::string& p,size_t limit){
    const auto& a=array(j,p);resource(a.size()<=limit,"identity count limit",p);
    std::vector<std::string> out;out.reserve(a.size());
    std::set<std::string,std::less<>> seen;
    for(size_t i=0;i<a.size();++i){
        auto v=identifier(a[i],p+"/"+std::to_string(i));ir(seen.insert(v).second,"duplicate stable ID",p);out.push_back(std::move(v));
    }return out;
}
enum class Kind:uint8_t { Undefined, Any, Unit, I64, Bool, Text, List, Record,
                          Cell, Resource, Context, Group, Task, Closure };
using Variables=std::set<std::string,std::less<>>;
constexpr uint32_t ALL_EFFECTS=EffectHeap|EffectActivation|EffectClock|EffectStateRead|
    EffectStateWrite|EffectAtomic|EffectForeign|EffectDynamic|EffectContext;
constexpr uint32_t REPLAY_UNSAFE=EffectHeap|EffectActivation|EffectClock|EffectAtomic|
    EffectForeign|EffectDynamic;
bool coordinate(std::string_view value){
    if(value.empty()||value.size()>128)return false;
    for(unsigned char c:value)if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||
                                (c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return false;
    return true;
}
bool base_type(std::string_view t){
    return t=="any"||t=="unit"||t=="i64"||t=="bool"||t=="text"||
           t=="context"||t=="group"||t=="task";
}
Kind type_kind(const Json& t,const Variables& variables,const std::string& p,size_t depth,size_t& nodes){
    resource(depth<=128&&++nodes<=16384,"type descriptor resource limit",p);
    if(t.is_text()){
        auto& name=t.as_text();
        if(variables.contains(name))return Kind::Any;
        if(name=="any")return Kind::Any;
        if(name=="unit")return Kind::Unit;
        if(name=="i64")return Kind::I64;
        if(name=="bool")return Kind::Bool;
        if(name=="text")return Kind::Text;
        if(name=="context")return Kind::Context;
        if(name=="group")return Kind::Group;
        if(name=="task")return Kind::Task;
        throw Error("E_IR","unknown or unbound type variable: "+name,p);
    }
    ir(t.is_object()&&t.as_object().size()==1,"invalid type descriptor",p);
    if(t.contains("list")){(void)type_kind(t.at("list"),variables,p+"/list",depth+1,nodes);return Kind::List;}
    if(t.contains("cell")){(void)type_kind(t.at("cell"),variables,p+"/cell",depth+1,nodes);return Kind::Cell;}
    if(t.contains("resource")){
        ir(t.at("resource").is_text()&&coordinate(t.at("resource").as_text()),"invalid resource role identity",p);
        return Kind::Resource;
    }
    if(t.contains("record")){
        ir(t.at("record").is_object(),"invalid record type",p);
        for(auto& [k,item]:t.at("record").as_object()){
            ir(!k.empty(),"empty record type field",p);
            (void)type_kind(item,variables,p+"/record/"+k,depth+1,nodes);
        }return Kind::Record;
    }
    if(t.contains("closure")){
        const auto& c=t.at("closure");
        std::set<std::string,std::less<>> members{"params","returns"};
        if(c.contains("target"))members.insert("target");
        if(c.contains("type_params"))members.insert("type_params");
        fieldset(c,members,p+"/closure");
        Variables scoped=variables;
        if(c.contains("type_params")){
            auto quant=ids(c.at("type_params"),p+"/closure/type_params",1024);
            for(auto& v:quant){ir(!base_type(v),"closure quantifier shadows base type",p);scoped.insert(v);}
        }
        if(c.contains("target"))(void)identifier(c.at("target"),p+"/closure/target");
        ir(c.at("params").is_object(),"invalid closure signature parameters",p);
        for(auto& [k,v]:c.at("params").as_object()){
            ir(!k.empty(),"empty closure parameter ID",p);
            (void)type_kind(v,scoped,p+"/closure/params/"+k,depth+1,nodes);
        }
        (void)type_kind(c.at("returns"),scoped,p+"/closure/returns",depth+1,nodes);
        return Kind::Closure;
    }
    throw Error("E_IR","unknown composite type descriptor",p);
}
Kind type_kind(const Json& t,const std::string& p,const Variables& variables={}){
    Size z;measure(t,z,p,0,16384,1024*1024);
    size_t nodes=0;return type_kind(t,variables,p,0,nodes);
}
bool foreign_type(const Json& t){
    if(t==Json("i64")||t==Json("bool")||t==Json("unit"))return true;
    if(!t.is_object()||t.as_object().size()!=1)return false;
    if(t.contains("resource"))return t.at("resource").is_text()&&coordinate(t.at("resource").as_text());
    if(t.contains("list"))return t.at("list")==Json("i64");
    if(t.contains("record")&&t.at("record").is_object()&&!t.at("record").as_object().empty()){
        for(auto& [k,v]:t.at("record").as_object())
            if(k.empty()||(v!=Json("i64")&&v!=Json("bool")))return false;
        return true;
    }
    return false;
}
Kind constant_kind(const Json& j){
    if(j.is_null())return Kind::Unit;
    if(j.is_bool())return Kind::Bool;
    if(j.is_int())return Kind::I64;
    if(j.is_text())return Kind::Text;
    if(j.is_array())return Kind::List;
    return Kind::Record;
}
struct PrimInfo{std::string_view name;uint8_t argc;bool pure;};
// Numeric index is the frozen enum position. Independent metadata only:
// this loader is linkable without frontend.cpp, and never calls lower().
constexpr PrimInfo primitives[]={
    {"add",2,true},{"sub",2,true},{"mul",2,true},{"div",2,true},{"mod",2,true},
    {"eq",2,true},{"ne",2,true},{"lt",2,true},{"le",2,true},{"gt",2,true},{"ge",2,true},
    {"and",2,true},{"or",2,true},{"not",1,true},{"select",3,true},
    {"len",1,true},{"get",2,true},{"append",2,true},{"remove",2,true},{"concat",2,true},
    {"is_list",1,true},{"is_record",1,true},
    {"alloc",1,false},{"read",1,false},{"write",2,false},{"context_id",0,false},
    {"group_new",2,false},{"group_close",1,false},{"group_cancel",2,false},{"now",0,false},
    {"cell_read",1,false},{"cell_write",2,false},
    {"keys",1,true},{"has",2,true},{"put",3,true},{"drop_key",2,true},
    {"is_i64",1,true},{"is_bool",1,true},{"is_text",1,true},{"is_unit",1,true},{"is_ref",1,true},
    {"slice",3,true},{"i64_text",1,true},{"text_i64",1,true},{"text_bytes",1,true},{"bytes_text",1,true},
    {"json_text",1,true},{"text_json",1,true},{"join_text",2,true}
};
static_assert(std::size(primitives)==size_t(Prim::JoinText)+1);
constexpr std::string_view op_names[]={"const","load","bind","unbind","list","record","prim","call","closure",
    "invoke","jump","jump_false","end","dup","pop","emit","wait","spawn","join","atomic_begin","atomic_end","foreign_call"};
static_assert(std::size(op_names)==size_t(Op::ForeignCall)+1);
Op parse_op(std::string_view name,const std::string& p){
    auto i=std::find(std::begin(op_names),std::end(op_names),name);
    ir(i!=std::end(op_names),"unknown opcode",p);
    auto op=Op(i-std::begin(op_names));
    return op;
}
struct Signature {std::vector<Kind> params;Kind result=Kind::Any;};
struct ClosureShape {
    int32_t target=-1;
    std::vector<std::string> ports;
    std::vector<Kind> kinds;
    Kind result=Kind::Any;
};
struct Loaded {
    Program program;std::vector<Signature> signatures,import_signatures;
    std::vector<ClosureShape> shapes;
    std::vector<std::vector<int32_t>> parameter_shapes,code_shapes;
    std::vector<int32_t> return_shapes;
    std::vector<std::vector<std::pair<uint32_t,std::string>>> known_invokes;
    size_t shape_fields=0,shape_bytes=0;
};
void read_headers(Loaded& out,const Json& j){
    fields(j,{"schema","entry","functions","imports"},"$");
    ir(integer(j.at("schema"),"$/schema")==1,"unsupported IR transport schema","$/schema");
    ir(j.at("functions").is_array(),"expected array","$/functions");
    const auto& defs=j.at("functions").as_array();
    resource(!defs.empty()&&defs.size()<=MAX_FUNCTIONS,"function count limit","$/functions");
    out.program.entry=index(j.at("entry"),defs.size(),"$/entry");
    out.program.functions.reserve(defs.size());out.signatures.reserve(defs.size());
    std::string previous;
    for(size_t i=0;i<defs.size();++i){
        auto p="$/functions/"+std::to_string(i);const auto& d=defs[i];
        fields(d,{"id","index","ports","locals","returns","exits","type_params","effect_mask",
                  "requires_atomic","may_pause","code"},p);
        ir(integer(d.at("index"),p+"/index")==int64_t(i),"noncanonical definition index",p);
        Function f;f.id=identifier(d.at("id"),p+"/id");
        ir(i==0||previous<f.id,"definition IDs not unique and sorted",p);previous=f.id;
        f.type_params=ids(d.at("type_params"),p+"/type_params",1024);
        Variables variables(f.type_params.begin(),f.type_params.end());
        for(auto& variable:variables)ir(!base_type(variable),"type parameter shadows base type",p);
        auto mask=integer(d.at("effect_mask"),p+"/effect_mask");
        ir(mask>=0&&uint64_t(mask)<=UINT32_MAX&&!(uint32_t(mask)&~ALL_EFFECTS),"invalid effect bits",p);
        f.effect_mask=uint32_t(mask);
        ir(d.at("requires_atomic").is_bool()&&d.at("may_pause").is_bool(),"invalid effect boolean",p);
        f.requires_atomic=d.at("requires_atomic").as_bool();
        ir(d.at("may_pause").as_bool()==bool(f.effect_mask&EFFECT_MAY_PAUSE),"inconsistent pause metadata",p);
        f.locals=ids(d.at("locals"),p+"/locals",MAX_LOCALS);
        f.exits=ids(d.at("exits"),p+"/exits",MAX_LOCALS);ir(!f.exits.empty(),"empty exit ports",p);
        Signature sig;sig.result=type_kind(d.at("returns"),p+"/returns",variables);f.returns=d.at("returns");
        ir(d.at("ports").is_array(),"expected array",p+"/ports");
        const auto& ports=d.at("ports").as_array();
        ir(ports.size()<=f.locals.size(),"parameter slots exceed locals",p);
        for(size_t k=0;k<ports.size();++k){
            auto q=p+"/ports/"+std::to_string(k);const auto& port=ports[k];
            fields(port,{"id","slot","type"},q);
            auto id=identifier(port.at("id"),q+"/id");
            ir(integer(port.at("slot"),q+"/slot")==int64_t(k)&&id==f.locals[k],"bad parameter-local mapping",q);
            ir(k==0||f.ports.back()<id,"parameter IDs not unique and sorted",q);
            f.ports.push_back(std::move(id));sig.params.push_back(type_kind(port.at("type"),q+"/type",variables));
            f.param_types.push_back(port.at("type"));
        }
        out.program.by_id.emplace(f.id,uint32_t(i));out.program.functions.push_back(std::move(f));
        out.signatures.push_back(std::move(sig));
    }
    const auto& imports_json=j.at("imports");ir(imports_json.is_array(),"expected import array","$/imports");
    const auto& imports=imports_json.as_array();resource(imports.size()<=MAX_FUNCTIONS,"import count limit","$/imports");
    std::map<std::tuple<std::string,std::string,std::string,std::string>,size_t> providers;
    previous.clear();
    for(size_t i=0;i<imports.size();++i){
        auto p="$/imports/"+std::to_string(i);const auto& d=imports[i];
        fields(d,{"id","index","package","version","operation","abi","ports","returns","effect"},p);
        ir(integer(d.at("index"),p+"/index")==int64_t(i),"noncanonical import index",p);
        Import imp;imp.id=identifier(d.at("id"),p+"/id");
        ir((i==0||previous<imp.id)&&!out.program.by_id.contains(imp.id),"duplicate/unsorted/colliding import stable ID",p);
        previous=imp.id;
        imp.package=identifier(d.at("package"),p+"/package");
        imp.version=identifier(d.at("version"),p+"/version");
        imp.operation=identifier(d.at("operation"),p+"/operation");
        imp.abi=string(d.at("abi"),p+"/abi");
        ir(coordinate(imp.package)&&coordinate(imp.version)&&coordinate(imp.operation)&&
           imp.version!="latest"&&imp.version!="head"&&imp.version!="stable","invalid pinned ABI coordinate",p);
        ir(imp.abi=="bind-c-v1"&&string(d.at("effect"),p+"/effect")=="external",
           "foreign import must declare exact supported ABI and external effect",p);
        ir(d.at("ports").is_array(),"expected import ports",p);const auto& ports=d.at("ports").as_array();
        resource(ports.size()<=MAX_LOCALS,"import port count limit",p);
        Signature signature;
        for(size_t n=0;n<ports.size();++n){
            auto q=p+"/ports/"+std::to_string(n);auto& port=ports[n];fields(port,{"id","slot","type"},q);
            auto name=identifier(port.at("id"),q+"/id");
            ir(integer(port.at("slot"),q+"/slot")==int64_t(n)&&(n==0||imp.ports.back()<name),"bad import slot mapping",q);
            ir(foreign_type(port.at("type")),"nonconcrete/unsupported C ABI type",q);
            signature.params.push_back(type_kind(port.at("type"),q+"/type"));
            imp.ports.push_back(std::move(name));imp.param_types.push_back(port.at("type"));
        }
        ir(foreign_type(d.at("returns")),"nonconcrete/unsupported C ABI result",p);
        signature.result=type_kind(d.at("returns"),p+"/returns");imp.returns=d.at("returns");
        auto coordinate_key=std::tuple{imp.package,imp.version,imp.operation,imp.abi};
        auto [it,inserted]=providers.emplace(std::move(coordinate_key),i);
        if(!inserted){
            auto& prior=out.program.imports.at(it->second);
            ir(prior.ports==imp.ports&&prior.param_types==imp.param_types&&prior.returns==imp.returns,
               "conflicting signatures for the same pinned ABI operation",p);
        }
        out.program.by_import.emplace(imp.id,uint32_t(i));out.program.imports.push_back(std::move(imp));
        out.import_signatures.push_back(std::move(signature));
    }
}
void read_code(Loaded& out,const Json& descriptor){
    size_t total=0;
    const auto& defs=descriptor.at("functions").as_array();
    for(size_t fidx=0;fidx<defs.size();++fidx){
        auto& f=out.program.functions[fidx];auto p="$/functions/"+std::to_string(fidx)+"/code";
        const auto& code=array(defs[fidx].at("code"),p);
        ir(!code.empty(),"empty definition body",p);
        resource(code.size()<=MAX_FN_CODE&&code.size()<=MAX_TOTAL_CODE-total,"IR instruction limit",p);total+=code.size();
        f.code.reserve(code.size());
        for(size_t pc=0;pc<code.size();++pc){
            auto q=p+"/"+std::to_string(pc);const auto& row=code[pc];
            ir(row.is_object()&&row.contains("op"),"missing opcode",q);
            Instruction i;i.op=parse_op(string(row.at("op"),q+"/op"),q);
            std::set<std::string,std::less<>> mandatory={"pc","op","a","b","path"};
            if(i.op==Op::Const||i.op==Op::Record||i.op==Op::Invoke)mandatory.insert("literal");
            if(i.op==Op::Call||i.op==Op::Spawn||i.op==Op::ForeignCall||i.op==Op::Closure)mandatory.insert("edges");
            if(i.op==Op::Closure&&row.contains("b")&&row.at("b").is_int()&&row.at("b").as_int()>0)
                mandatory.insert("refs");
            if(i.op==Op::Emit||i.op==Op::Wait)mandatory.insert("text");
            if(i.op==Op::Prim)mandatory.insert("primitive");
            fieldset(row,mandatory,q);
            ir(integer(row.at("pc"),q+"/pc")==int64_t(pc),"noncanonical instruction PC",q);
            i.a=i32(row.at("a"),q+"/a");i.b=i32(row.at("b"),q+"/b");
            i.path=string(row.at("path"),q+"/path");
            ir(i.path.starts_with("$"),"invalid source location metadata",q);
            resource(i.path.size()<=16384,"source path limit",q);
            auto require_zero=[&](bool a,bool b){ir((!a||i.a==0)&&(!b||i.b==0),"noncanonical unused instruction operand",q);};
            auto read_edges=[&](size_t n){
                ir(row.at("edges").is_array(),"expected array",q+"/edges");
                const auto& edges=row.at("edges").as_array();
                ir(edges.size()==n,"call slot count mismatch",q);
                std::vector<bool> used(n,false);
                for(auto& edge:edges){auto e=index(edge,n,q+"/edges");
                    ir(!used[e],"duplicate call slot",q);used[e]=true;i.edges.push_back(e);}
            };
            switch(i.op){
            case Op::Const:require_zero(true,true);i.literal=row.at("literal");break;
            case Op::Load:case Op::Bind:case Op::Unbind:
                require_zero(false,true);ir(i.a>=0&&size_t(i.a)<f.locals.size(),"invalid local slot",q);break;
            case Op::List:
                require_zero(false,true);ir(i.a>=0&&size_t(i.a)<=MAX_STACK,"invalid list arity",q);break;
            case Op::Record:{
                require_zero(false,true);
                auto names=ids(row.at("literal"),q+"/literal",MAX_STACK);
                ir(i.a>=0&&size_t(i.a)==names.size()&&std::is_sorted(names.begin(),names.end()),"record key layout mismatch",q);
                i.literal=row.at("literal");break;
            }
            case Op::Prim:{
                ir(i.a>=0&&size_t(i.a)<std::size(primitives),"unknown primitive enum",q);
                auto& spec=primitives[i.a];
                ir(string(row.at("primitive"),q+"/primitive")==spec.name&&i.b==spec.argc,"primitive number/name/arity mismatch",q);
                break;
            }
            case Op::Call:case Op::Spawn:case Op::ForeignCall:{
                bool foreign=i.op==Op::ForeignCall;
                auto targets=foreign?out.program.imports.size():out.program.functions.size();
                ir(i.a>=0&&size_t(i.a)<targets,"invalid call target",q);
                auto n=foreign?out.program.imports[i.a].ports.size():out.program.functions[i.a].ports.size();
                if(i.op==Op::Spawn)ir(i.b==-1||(i.b>=0&&size_t(i.b)<f.locals.size()),"invalid spawned task bind slot",q);
                else ir(i.b>=0&&size_t(i.b)==n,"wrong call slot count",q);
                read_edges(n);break;
            }
            case Op::Closure:{
                ir(i.a>=0&&size_t(i.a)<out.program.functions.size(),"invalid closure target",q);
                auto target_ports=out.program.functions[size_t(i.a)].ports.size();
                ir(i.b>=0&&size_t(i.b)<=target_ports,"invalid capture count",q);
                const auto& edges=row.at("edges");
                ir(edges.is_array()&&edges.as_array().size()==size_t(i.b),"capture edge count mismatch",q);
                std::vector<bool> used(target_ports,false);
                for(auto& edge:edges.as_array()){
                    auto n=index(edge,target_ports,q+"/edges");
                    ir(!used[n],"duplicate captured port",q);used[n]=true;i.edges.push_back(n);
                }
                if(i.b){
                    const auto& refs=row.at("refs");ir(refs.is_array()&&refs.as_array().size()==size_t(i.b),"capture reference count mismatch",q);
                    for(auto& ref:refs.as_array()){
                        auto slot=i32(ref,q+"/refs");ir(slot==-1||(slot>=0&&size_t(slot)<f.locals.size()),"invalid captured local slot",q);
                        i.refs.push_back(slot);
                    }
                }
                break;
            }
            case Op::Invoke:{
                require_zero(false,true);
                auto names=ids(row.at("literal"),q+"/literal",MAX_STACK);
                ir(i.a>=0&&size_t(i.a)==names.size(),"dynamic invocation port count mismatch",q);
                i.literal=row.at("literal");break;
            }
            case Op::Emit:case Op::Wait:{
                i.text=identifier(row.at("text"),q+"/text");
                if(i.op==Op::Emit){
                    ir((i.a==0||i.a==1)&&i.b==0,"invalid emit metadata",q);
                    ir(!i.text.starts_with("@callback/"),"ordinary emit cannot forge reserved callback event",q);
                }else{
                    ir(i.a>=0&&size_t(i.a)<f.locals.size()&&(i.b==0||i.b==1),"invalid wait metadata",q);
                    if(i.text.starts_with("@callback/"))ir(coordinate(std::string_view(i.text).substr(10)),
                                                           "invalid registered callback ID",q);
                }break;
            }
            case Op::Join:
                require_zero(false,true);ir(i.a>=0&&size_t(i.a)<f.locals.size(),"invalid join slot",q);break;
            case Op::AtomicBegin:case Op::AtomicEnd:
                require_zero(false,true);ir(i.a>=0&&size_t(i.a)<code.size(),"invalid atomic region link",q);break;
            case Op::Jump:case Op::JumpFalse:
                require_zero(false,true);
                // Unreachable jumps from syntactically ended branches may
                // target one-past-end in canonical Stage0 IR. Reachable CFG
                // falloff is rejected independently.
                ir(i.a>=0&&size_t(i.a)<=code.size(),"invalid jump target",q);break;
            case Op::End:
                require_zero(false,true);ir(i.a>=0&&size_t(i.a)<f.exits.size(),"invalid exit index",q);break;
            case Op::Dup:case Op::Pop:require_zero(true,true);break;
            default:throw Error("E_UNSUPPORTED","opcode not verified",q);
            }
            f.code.push_back(std::move(i));
        }
    }
}
uint32_t primitive_effect(Prim op){
    switch(op){
    case Prim::Alloc:case Prim::Read:case Prim::Write:return EffectHeap;
    case Prim::GroupNew:case Prim::GroupClose:case Prim::GroupCancel:return EffectActivation;
    case Prim::Now:return EffectClock;
    case Prim::CellRead:return EffectStateRead;
    case Prim::CellWrite:return EffectStateWrite;
    case Prim::ContextId:return EffectContext;
    default:return 0;
    }
}
struct CallEdge{uint32_t target;bool inside;std::string path;};
struct LocalEffects {
    uint32_t mask=0;bool needs_atomic=false;
    std::vector<CallEdge> calls;
    std::vector<std::pair<uint32_t,std::string>> spawns;
};
void verify_effects(const Loaded& loaded){
    size_t count=loaded.program.functions.size();
    std::vector<LocalEffects> local(count);
    // Every instruction, even statically unreachable, is covered by the
    // atomic-region/permission proof, not just normal execution traces.
    for(size_t fid=0;fid<count;++fid){
        auto& f=loaded.program.functions[fid];auto n=f.code.size();
        std::vector<int32_t> region(n,-1);
        int32_t active=-1;
        for(size_t pc=0;pc<n;++pc){
            const auto& i=f.code[pc];
            region[pc]=active;
            if(i.op==Op::AtomicBegin){
                ir(active<0,"nested/overlapping atomic region",i.path);
                ir(i.a>int32_t(pc)&&f.code[size_t(i.a)].op==Op::AtomicEnd&&
                   f.code[size_t(i.a)].a==int32_t(pc),"atomic region pointers not reciprocal",i.path);
                active=int32_t(pc);
            }else if(i.op==Op::AtomicEnd){
                ir(active>=0&&i.a==active&&f.code[size_t(active)].a==int32_t(pc),
                   "atomic end without matching begin",i.path);
                active=-1;
            }
        }
        ir(active<0,"unclosed atomic region","$/functions/"+std::to_string(fid));
        auto& e=local[fid];
        auto where=[&](size_t pc){return pc<n?region[pc]:-1;};
        for(size_t pc=0;pc<n;++pc){
            const auto& i=f.code[pc];bool inside=region[pc]>=0;
            uint32_t mask=0;
            switch(i.op){
            case Op::Prim:
                mask=primitive_effect(Prim(i.a));
                if(Prim(i.a)==Prim::CellWrite&&!inside)e.needs_atomic=true;
                break;
            case Op::Call:e.calls.push_back({uint32_t(i.a),inside,i.path});break;
            case Op::Closure:mask=EffectHeap;break;
            case Op::Invoke:mask=EffectDynamic;break;
            case Op::Spawn:e.spawns.emplace_back(uint32_t(i.a),i.path);mask=EffectActivation;break;
            case Op::Emit:case Op::Wait:case Op::Join:mask=EffectActivation;break;
            case Op::AtomicBegin:mask=EffectAtomic;break;
            case Op::ForeignCall:mask=EffectForeign;break;
            default:break;
            }
            e.mask|=mask;
            if(inside)ir(!(mask&REPLAY_UNSAFE)&&i.op!=Op::End,
                         "external/scheduling/heap/nested or ending opcode in atomic retry region",i.path);
            auto edge=[&](size_t target){
                ir(where(target)==region[pc],"control edge crosses atomic boundary without activation",i.path);
            };
            if(i.op==Op::AtomicBegin)ir(pc+1<n&&region[pc+1]==int32_t(pc),"invalid atomic entry",i.path);
            else if(i.op==Op::AtomicEnd)ir(where(pc+1)==-1,"invalid atomic exit",i.path);
            else if(i.op==Op::Jump)edge(size_t(i.a));
            else if(i.op==Op::JumpFalse){edge(size_t(i.a));edge(pc+1);}
            else if(i.op!=Op::End)edge(pc+1);
        }
        // A known closure target is an additional proven local effect edge.
        // Unknown dynamic targets remain explicitly EffectDynamic; they
        // cannot be considered pure and runtime checks their actual pinned
        // definition at the invocation boundary.
        for(auto& [target,path]:loaded.known_invokes[fid])
            e.calls.push_back({target,false,path});
    }
    // Effects from local direct operations plus all direct callees, including
    // recursive SCCs. Propagate monotone facts along reverse call edges.
    std::vector<std::vector<std::pair<uint32_t,bool>>> reverse(count);
    std::deque<uint32_t> queue;std::vector<bool> queued(count,false);
    for(uint32_t i=0;i<count;++i){
        for(auto& edge:local[i].calls)reverse[edge.target].emplace_back(i,edge.inside);
        if(local[i].mask||local[i].needs_atomic){queue.push_back(i);queued[i]=true;}
    }
    while(!queue.empty()){
        auto i=queue.front();queue.pop_front();queued[i]=false;
        for(auto [caller,inside]:reverse[i]){
            auto& dst=local[caller];auto& callee=local[i];
            uint32_t mask=dst.mask|callee.mask;
            bool needs=dst.needs_atomic||(callee.needs_atomic&&!inside);
            if(mask!=dst.mask||needs!=dst.needs_atomic){
                dst.mask=mask;dst.needs_atomic=needs;
                if(!queued[caller]){queue.push_back(caller);queued[caller]=true;}
            }
        }
    }
    for(size_t i=0;i<count;++i){
        const auto& f=loaded.program.functions[i];auto& e=local[i];auto p="$/functions/"+std::to_string(i);
        if(!(e.mask&EffectDynamic)){
            ir(f.effect_mask==e.mask&&f.requires_atomic==e.needs_atomic,
               "effect/transaction declaration does not match recomputed instruction/callee behavior",p);
        }else{
            // A dynamic target is not statically identical to an arbitrary
            // source-observed target or another pinned revision. Required
            // effects must all be declared; additional bits are conservative
            // restrictions, never grants. EffectDynamic itself is mandatory.
            ir((f.effect_mask&e.mask)==e.mask&&(!e.needs_atomic||f.requires_atomic),
               "dynamic declaration omits mandatory effects or transaction requirement",p);
        }
        for(auto& call:e.calls){
            const auto& callee=loaded.program.functions[call.target];
            ir((f.effect_mask&callee.effect_mask)==callee.effect_mask&&
               (call.inside||!callee.requires_atomic||f.requires_atomic),
               "caller omits verified callee obligations",call.path);
            if(call.inside)ir(!(callee.effect_mask&REPLAY_UNSAFE),"transitive call is not replay safe",call.path);
        }
        for(auto& [target,path]:e.spawns)
            ir(!loaded.program.functions[target].requires_atomic,"spawn target requires an enclosing transaction",path);
    }
    ir(!loaded.program.functions[loaded.program.entry].requires_atomic,
       "entry requires an enclosing transaction","$/entry");
}
void charge_shape(Loaded& loaded,size_t fields,size_t bytes,const std::string& p){
    constexpr size_t MAX_SHAPE_FIELDS=2'000'000,MAX_SHAPE_BYTES=64*1024*1024;
    resource(fields+1<=MAX_SHAPE_FIELDS-loaded.shape_fields&&
             bytes<=MAX_SHAPE_BYTES-loaded.shape_bytes,"closure metadata proof limit",p);
    loaded.shape_fields+=fields+1;loaded.shape_bytes+=bytes;
}
void shape_key_bytes(size_t& sum,const std::string& key,const std::string& p){
    constexpr size_t MAX_SHAPE_BYTES=64*1024*1024;
    resource(key.size()+32<=MAX_SHAPE_BYTES-sum,"closure signature byte limit",p);
    sum+=key.size()+32;
}
int32_t add_shape(Loaded& loaded,ClosureShape shape){
    int32_t id=int32_t(loaded.shapes.size());loaded.shapes.push_back(std::move(shape));return id;
}
int32_t shape_from_type(Loaded& loaded,const Json& type,const Variables& outer,const std::string& path){
    if(!type.is_object()||!type.contains("closure"))return -1;
    const auto& c=type.at("closure");ClosureShape shape;Variables vars=outer;
    if(c.contains("type_params"))for(auto& v:c.at("type_params").as_array())vars.insert(v.as_text());
    if(c.contains("target")){
        auto i=loaded.program.by_id.find(c.at("target").as_text());
        if(i!=loaded.program.by_id.end())shape.target=int32_t(i->second);
    }
    size_t bytes=32;
    for(auto& [key,_]:c.at("params").as_object())shape_key_bytes(bytes,key,path);
    charge_shape(loaded,c.at("params").as_object().size(),bytes,path);
    for(auto& [key,t]:c.at("params").as_object()){
        shape.ports.push_back(key);shape.kinds.push_back(type_kind(t,path,vars));
    }
    shape.result=type_kind(c.at("returns"),path,vars);return add_shape(loaded,std::move(shape));
}
void catalog_shapes(Loaded& loaded){
    auto count=loaded.program.functions.size();loaded.parameter_shapes.resize(count);
    loaded.return_shapes.assign(count,-1);loaded.code_shapes.resize(count);loaded.known_invokes.resize(count);
    for(size_t fid=0;fid<count;++fid){
        const auto& f=loaded.program.functions[fid];Variables vars(f.type_params.begin(),f.type_params.end());
        auto path="$/functions/"+std::to_string(fid);
        for(auto& type:f.param_types)loaded.parameter_shapes[fid].push_back(shape_from_type(loaded,type,vars,path));
        if(f.exits.size()==1&&f.exits.front()=="value")
            loaded.return_shapes[fid]=shape_from_type(loaded,f.returns,vars,path);
        auto& code=loaded.code_shapes[fid];code.assign(f.code.size(),-1);
        for(size_t pc=0;pc<f.code.size();++pc){
            auto& i=f.code[pc];
            if(i.op!=Op::Closure)continue;
            const auto& target=loaded.program.functions[size_t(i.a)];
            auto& signature=loaded.signatures[size_t(i.a)];
            ClosureShape shape;shape.target=i.a;
            std::vector<bool> captured(target.ports.size(),false);
            for(auto edge:i.edges)captured[edge]=true;
            size_t bytes=32;
            for(size_t k=0;k<target.ports.size();++k)if(!captured[k])shape_key_bytes(bytes,target.ports[k],i.path);
            charge_shape(loaded,target.ports.size()-i.edges.size(),bytes,i.path);
            for(size_t k=0;k<target.ports.size();++k)if(!captured[k]){
                shape.ports.push_back(target.ports[k]);shape.kinds.push_back(signature.params[k]);
            }
            shape.result=target.exits.size()==1&&target.exits.front()=="value"?signature.result:Kind::Record;
            code[pc]=add_shape(loaded,std::move(shape));
        }
    }
}
bool compatible(Kind value,Kind expected){return value==Kind::Any||expected==Kind::Any||value==expected;}
Kind merge(Kind a,Kind b){return a==b?a:Kind::Any;}
struct Fact {
    Kind kind=Kind::Undefined;
    int32_t origin=-1,shape=-1;
    bool operator==(const Fact&)const=default;
};
struct State {std::vector<Fact> stack,locals;};
Fact merge_fact(Fact a,Fact b,bool local){
    if(local&&(a.kind==Kind::Undefined||b.kind==Kind::Undefined))return {};
    auto kind=merge(a.kind,b.kind);
    return {kind,a.origin==b.origin?a.origin:-1,a.shape==b.shape?a.shape:-1};
}
void expected(Kind actual,Kind wanted,bool diagnoses,const std::string& p){
    if(diagnoses)ir(compatible(actual,wanted),"known type mismatch in IR",p);
}
Kind primitive_result(Prim op,const std::vector<Kind>& a,bool diagnostics,const std::string& p){
    auto req=[&](size_t i,Kind wanted){expected(a.at(i),wanted,diagnostics,p);};
    auto collection=[&](size_t i,bool text_ok){
        if(diagnostics)ir(a.at(i)==Kind::Any||a.at(i)==Kind::List||a.at(i)==Kind::Record||
                          (text_ok&&a.at(i)==Kind::Text),"known noncollection operand",p);
    };
    switch(op){
    case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:
        req(0,Kind::I64);req(1,Kind::I64);return Kind::I64;
    case Prim::Lt:case Prim::Le:case Prim::Gt:case Prim::Ge:
        req(0,Kind::I64);req(1,Kind::I64);return Kind::Bool;
    case Prim::Eq:case Prim::Ne:
        // Runtime equality is defined across exact Value categories. A
        // source may have erased a concrete operand to any, so the IR
        // safety checker must not reject a well-defined equality.
        return Kind::Bool;
    case Prim::And:case Prim::Or:req(0,Kind::Bool);req(1,Kind::Bool);return Kind::Bool;
    case Prim::Not:req(0,Kind::Bool);return Kind::Bool;
    case Prim::Select:req(0,Kind::Bool);return merge(a[1],a[2]);
    case Prim::Len:collection(0,true);return Kind::I64;
    case Prim::Get:
        collection(0,false);
        if(a[0]==Kind::List)req(1,Kind::I64);
        else if(a[0]==Kind::Record)req(1,Kind::Text);
        else if(diagnostics)ir(a[1]==Kind::Any||a[1]==Kind::I64||a[1]==Kind::Text,"invalid get index/key kind",p);
        return Kind::Any;
    case Prim::Append:req(0,Kind::List);return Kind::List;
    case Prim::Remove:req(0,Kind::List);req(1,Kind::I64);return Kind::List;
    case Prim::Concat:req(0,Kind::Text);req(1,Kind::Text);return Kind::Text;
    case Prim::IsList:case Prim::IsRecord:case Prim::IsI64:case Prim::IsBool:
    case Prim::IsText:case Prim::IsUnit:case Prim::IsRef:return Kind::Bool;
    case Prim::Keys:req(0,Kind::Record);return Kind::List;
    case Prim::Has:req(0,Kind::Record);req(1,Kind::Text);return Kind::Bool;
    case Prim::Put:
        collection(0,false);
        if(a[0]==Kind::Record)req(1,Kind::Text);
        else if(a[0]==Kind::List)req(1,Kind::I64);
        else if(diagnostics)ir(a[1]==Kind::Any||a[1]==Kind::I64||a[1]==Kind::Text,"invalid put index/key",p);
        return a[0];
    case Prim::DropKey:req(0,Kind::Record);req(1,Kind::Text);return Kind::Record;
    case Prim::Slice:
        if(diagnostics)ir(a[0]==Kind::Any||a[0]==Kind::Text||a[0]==Kind::List,"invalid slice collection",p);
        req(1,Kind::I64);req(2,Kind::I64);return a[0];
    case Prim::I64Text:req(0,Kind::I64);return Kind::Text;
    case Prim::TextI64:req(0,Kind::Text);return Kind::I64;
    case Prim::TextBytes:req(0,Kind::Text);return Kind::List;
    case Prim::BytesText:req(0,Kind::List);return Kind::Text;
    case Prim::JsonText:return Kind::Text;
    case Prim::TextJson:req(0,Kind::Text);return Kind::Any;
    case Prim::JoinText:req(0,Kind::List);req(1,Kind::Text);return Kind::Text;
    case Prim::Alloc:return Kind::Cell;
    case Prim::Read:req(0,Kind::Cell);return Kind::Any;
    case Prim::Write:req(0,Kind::Cell);return Kind::Bool;
    case Prim::ContextId:return Kind::Context;
    case Prim::GroupNew:req(0,Kind::I64);req(1,Kind::I64);return Kind::Group;
    case Prim::GroupClose:req(0,Kind::Group);return Kind::Bool;
    case Prim::GroupCancel:req(0,Kind::Group);req(1,Kind::Task);return Kind::Bool;
    case Prim::Now:return Kind::I64;
    case Prim::CellRead:req(0,Kind::Text);return Kind::Any;
    case Prim::CellWrite:req(0,Kind::Text);return Kind::Bool;
    default:throw Error("E_UNSUPPORTED","unverified primitive",p);
    }
}
struct Flow {std::array<size_t,2> next{};unsigned count=0;bool end=false;};
Flow transfer(const Loaded& loaded,size_t fid,size_t pc,State& s,bool diagnostics,
              std::vector<std::pair<uint32_t,std::string>>* known=nullptr){
    const auto& f=loaded.program.functions[fid];const auto& i=f.code[pc];const auto& path=i.path;
    auto take=[&](size_t n){
        ir(n<=s.stack.size(),"operand stack underflow",path);
        auto begin=s.stack.end()-n;std::vector<Fact> values(begin,s.stack.end());s.stack.erase(begin,s.stack.end());return values;
    };
    auto pop=[&](){ir(!s.stack.empty(),"operand stack underflow",path);auto result=s.stack.back();s.stack.pop_back();return result;};
    auto push=[&](Fact fact){resource(s.stack.size()<MAX_STACK,"operand stack bound",path);s.stack.push_back(fact);};
    auto kind_push=[&](Kind kind,int32_t shape=-1){push(Fact{kind,-1,shape});};
    auto clear_origin=[&](int32_t slot){
        for(auto& value:s.stack)if(value.origin==slot)value.origin=-1;
    };
    Flow flow{{pc+1,0},1,false};
    switch(i.op){
    case Op::Const:kind_push(constant_kind(i.literal));break;
    case Op::Load:{
        auto fact=s.locals[size_t(i.a)];
        if(diagnostics)ir(fact.kind!=Kind::Undefined,"load of possibly uninitialized local",path);
        if(fact.kind==Kind::Undefined)fact.kind=Kind::Any;
        fact.origin=i.a;push(fact);break;
    }
    case Op::Bind:{
        auto value=pop();clear_origin(i.a);value.origin=-1;s.locals[size_t(i.a)]=value;break;
    }
    case Op::Unbind:clear_origin(i.a);s.locals[size_t(i.a)]={};break;
    case Op::List:(void)take(size_t(i.a));kind_push(Kind::List);break;
    case Op::Record:(void)take(size_t(i.a));kind_push(Kind::Record);break;
    case Op::Prim:{
        auto facts=take(size_t(i.b));std::vector<Kind> args;args.reserve(facts.size());
        for(auto& v:facts)args.push_back(v.kind);
        kind_push(primitive_result(Prim(i.a),args,diagnostics,path));break;
    }
    case Op::Call:case Op::Spawn:case Op::ForeignCall:{
        auto values=take(i.edges.size());bool foreign=i.op==Op::ForeignCall;
        const auto& sig=foreign?loaded.import_signatures[size_t(i.a)]:loaded.signatures[size_t(i.a)];
        for(size_t j=0;j<values.size();++j)expected(values[j].kind,sig.params[i.edges[j]],diagnostics,path);
        if(foreign){kind_push(sig.result);break;}
        auto& callee=loaded.program.functions[size_t(i.a)];
        std::map<std::string,Kind,std::less<>> inferred;
        Variables vars(callee.type_params.begin(),callee.type_params.end());
        for(size_t j=0;j<values.size();++j){
            const auto& type=callee.param_types[i.edges[j]];
            if(type.is_text()&&vars.contains(type.as_text())){
                auto [it,first]=inferred.emplace(type.as_text(),values[j].kind);
                if(!first){
                    if(diagnostics)ir(compatible(it->second,values[j].kind),"known generic argument category mismatch",path);
                    if(it->second==Kind::Any)it->second=values[j].kind;
                }
            }
        }
        if(i.op==Op::Spawn){
            expected(pop().kind,Kind::Group,diagnostics,path);
            ir(s.stack.empty(),"spawn statement leaves operands",path);
            if(i.b>=0)s.locals[size_t(i.b)]={Kind::Task,-1,-1};
            break;
        }
        auto result=sig.result;
        if(callee.returns.is_text()&&inferred.contains(callee.returns.as_text()))result=inferred.at(callee.returns.as_text());
        kind_push(callee.exits.size()==1&&callee.exits.front()=="value"?result:Kind::Record,
                  loaded.return_shapes[size_t(i.a)]);break;
    }
    case Op::Closure:{
        auto values=take(i.edges.size());const auto& signature=loaded.signatures[size_t(i.a)];
        for(size_t j=0;j<values.size();++j){
            auto ref=i.refs[j];
            if(ref>=0){
                const auto& cell=s.locals[size_t(ref)];
                if(diagnostics){
                    ir(cell.kind!=Kind::Undefined,"capture of possibly uninitialized local",path);
                    ir(values[j].origin==ref,"capture alias does not correspond to actual loaded local",path);
                }
                expected(cell.kind==Kind::Undefined?Kind::Any:cell.kind,signature.params[i.edges[j]],diagnostics,path);
            }else expected(values[j].kind,signature.params[i.edges[j]],diagnostics,path);
        }
        kind_push(Kind::Closure,loaded.code_shapes[fid][pc]);break;
    }
    case Op::Invoke:{
        auto values=take(size_t(i.a));auto closure=pop();
        expected(closure.kind,Kind::Closure,diagnostics,path);
        Kind result=Kind::Any;
        if(closure.shape>=0){
            auto& shape=loaded.shapes.at(size_t(closure.shape));auto& ports=i.literal.as_array();
            if(diagnostics){
                ir(ports.size()==shape.ports.size(),"dynamic call has wrong remaining port count",path);
                for(size_t j=0;j<ports.size();++j){
                    auto& name=ports[j].as_text();
                    auto it=std::lower_bound(shape.ports.begin(),shape.ports.end(),name);
                    ir(it!=shape.ports.end()&&*it==name,"dynamic call unknown remaining port",path);
                    expected(values[j].kind,shape.kinds[size_t(it-shape.ports.begin())],true,path);
                }
            }
            result=shape.result;
            if(known&&shape.target>=0)known->emplace_back(uint32_t(shape.target),path);
        }
        kind_push(result);break;
    }
    case Op::Emit:
        if(i.a)expected(pop().kind,Kind::Context,diagnostics,path);
        (void)pop();ir(s.stack.empty(),"emit statement leaves operands",path);break;
    case Op::Wait:
        if(i.b)expected(pop().kind,Kind::I64,diagnostics,path);
        ir(s.stack.empty(),"wait statement leaves operands",path);
        s.locals[size_t(i.a)]={Kind::Record,-1,-1};break;
    case Op::Join:
        expected(pop().kind,Kind::Group,diagnostics,path);ir(s.stack.empty(),"join statement leaves operands",path);
        s.locals[size_t(i.a)]={Kind::List,-1,-1};break;
    case Op::AtomicBegin:case Op::AtomicEnd:
        ir(s.stack.empty(),"atomic retry boundaries require an empty operand stack",path);break;
    case Op::Jump:flow.next[0]=size_t(i.a);break;
    case Op::JumpFalse:
        expected(pop().kind,Kind::Bool,diagnostics,path);flow.next[1]=size_t(i.a);flow.count=2;break;
    case Op::End:
        ir(s.stack.size()==1,"end requires exactly one result on operand stack",path);
        expected(pop().kind,loaded.signatures[fid].result,diagnostics,path);flow.count=0;flow.end=true;break;
    case Op::Dup:ir(!s.stack.empty(),"operand stack underflow",path);push(s.stack.back());break;
    case Op::Pop:(void)pop();break;
    default:throw Error("E_UNSUPPORTED","unverified opcode",path);
    }
    return flow;
}
void verify_cfg(Loaded& loaded,size_t fid,size_t& work){
    const auto& f=loaded.program.functions[fid];auto n=f.code.size();
    std::vector<std::optional<State>> states(n);std::deque<size_t> queue;
    std::vector<bool> in_queue(n,false);
    State initial;initial.locals.resize(f.locals.size());
    const auto& params=loaded.signatures[fid].params;
    for(size_t i=0;i<params.size();++i)initial.locals[i]={params[i],-1,loaded.parameter_shapes[fid][i]};
    states[0]=std::move(initial);queue.push_back(0);in_queue[0]=true;size_t cells=f.locals.size();bool has_end=false;
    auto cost=[&](size_t count){
        resource(count<=MAX_ANALYSIS_WORK-work,"IR verification work limit","$/functions/"+std::to_string(fid));work+=count;
    };
    auto enqueue=[&](size_t target,const State& from,const std::string& path){
        ir(target<n,"reachable control falls out of definition",path);
        bool changed=false;
        if(!states[target]){
            auto bytes=from.stack.size()+from.locals.size();
            resource(bytes<=MAX_STATE_CELLS-cells,"IR control-state storage limit",path);cells+=bytes;
            states[target]=from;changed=true;
        }else{
            auto& to=*states[target];
            ir(to.stack.size()==from.stack.size(),"inconsistent stack height at control merge",path);
            for(size_t j=0;j<to.stack.size();++j){auto k=merge_fact(to.stack[j],from.stack[j],false);if(k!=to.stack[j]){to.stack[j]=k;changed=true;}}
            for(size_t j=0;j<to.locals.size();++j){
                auto k=merge_fact(to.locals[j],from.locals[j],true);
                if(k!=to.locals[j]){to.locals[j]=k;changed=true;}
            }
        }
        if(changed&&!in_queue[target]){queue.push_back(target);in_queue[target]=true;}
    };
    // First solve a finite abstract CFG to a fixed point. Type checks are
    // performed on the merged states, not on whichever predecessor happened
    // to arrive first. This avoids unsound acceptance and spurious rejection
    // of dynamic branches. Slot-initialization facts intersect at joins.
    while(!queue.empty()){
        auto pc=queue.front();queue.pop_front();in_queue[pc]=false;
        State state=*states[pc];cost(state.locals.size()+state.stack.size()+1);
        auto flow=transfer(loaded,fid,pc,state,false);has_end=has_end||flow.end;
        for(unsigned j=0;j<flow.count;++j){cost(state.locals.size()+state.stack.size()+1);enqueue(flow.next[j],state,f.code[pc].path);}
    }
    ir(has_end,"no reachable explicit exit","$/functions/"+std::to_string(fid));
    for(size_t pc=0;pc<n;++pc)if(states[pc]){
        auto state=*states[pc];cost(state.locals.size()+state.stack.size()+1);
        (void)transfer(loaded,fid,pc,state,true,&loaded.known_invokes[fid]);
    }
}

// Independent schema2 transport admission into the SAME Program/Function/
// Instruction and VM as legacy schema1. New source profile is deliberately
// pure fixed32 scalar: no Any, implicit conversions, imports or effects.
// This is only an input adapter, not another execution implementation.
enum class SKind:uint8_t {Unset,I32,U32,Bool,I64};
SKind scalar_type(const Json& t,const std::string& p,bool mixed){
    if(canonical_bool(t))return SKind::Bool;
    if(t==canonical_integer_json(Int32S))return SKind::I32;
    if(t==canonical_integer_json(Int32U))return SKind::U32;
    if(mixed&&t==canonical_integer_json(Int64S))return SKind::I64;
    throw Error("E_IR","unsupported or noncanonical scalar wire type",p);
}
bool sint(SKind k){return k==SKind::I32||k==SKind::U32||k==SKind::I64;}
Json scalar32_json(SKind k){
    if(k==SKind::I64)return canonical_integer_json(Int64S);
    if(k==SKind::I32)return canonical_integer_json(Int32S);
    if(k==SKind::U32)return canonical_integer_json(Int32U);
    if(k==SKind::Bool)return Json::Object{{"kind","bool"}};
    throw Error("E_IR","undefined scalar type");
}
struct ScalarSignature {std::vector<SKind> params;SKind returns=SKind::Unset;};
struct ScalarState {std::vector<SKind> stack,locals;};
Program load_scalar(const Json& descriptor,bool mixed){
    auto scalar32_type=[&](const Json& t,const std::string& p){return scalar_type(t,p,mixed);};
    fields(descriptor,{"schema","entry","functions","imports"},"$");
    ir(descriptor.at("schema")==Json(mixed?4:2),"scalar schema/version mismatch","$/schema");
    ir(array(descriptor.at("imports"),"$/imports").empty(),"schema2 imports unsupported","$/imports");
    ir(descriptor.at("functions").is_array(),"expected functions array","$/functions");
    const auto& defs=descriptor.at("functions").as_array();
    resource(!defs.empty()&&defs.size()<=MAX_FUNCTIONS,"schema2 function bound","$/functions");
    Program out;out.source_schema=mixed?4:2;out.extended_scalar=true;
    out.entry=index(descriptor.at("entry"),defs.size(),"$/entry");
    std::vector<ScalarSignature> sigs;std::string previous;
    for(size_t j=0;j<defs.size();++j){
        auto p="$/functions/"+std::to_string(j);auto& d=defs[j];
        fields(d,{"id","index","ports","returns","exits","locals","type_params","effect_mask","requires_atomic","may_pause","code"},p);
        ir(integer(d.at("index"),p+"/index")==int64_t(j),"noncanonical function index",p);
        Function f;f.id=identifier(d.at("id"),p+"/id");
        ir(j==0||previous<f.id,"duplicate/unsorted function IDs",p);previous=f.id;
        ir(d.at("effect_mask")==Json(0)&&d.at("requires_atomic")==Json(false)&&d.at("may_pause")==Json(false),"schema2 effect profile violation",p);
        ir(array(d.at("type_params"),p+"/type_params").empty(),"schema2 generics unsupported",p);
        f.exits=ids(d.at("exits"),p+"/exits",MAX_LOCALS);
        ir(f.exits==std::vector<std::string>{"value"},"schema2 single value exit required",p);
        f.locals=ids(d.at("locals"),p+"/locals",MAX_LOCALS);
        ScalarSignature s;s.returns=scalar32_type(d.at("returns"),p+"/returns");f.returns=d.at("returns");
        ir(d.at("ports").is_array(),"expected ports array",p+"/ports");
        const auto& ports=d.at("ports").as_array();
        ir(ports.size()<=f.locals.size(),"parameter-local mapping",p);
        for(size_t k=0;k<ports.size();++k){
            auto q=p+"/ports/"+std::to_string(k);auto& a=ports[k];
            fields(a,{"id","slot","type"},q);auto id=identifier(a.at("id"),q+"/id");
            ir(integer(a.at("slot"),q+"/slot")==int64_t(k)&&f.locals[k]==id&&(k==0||f.ports.back()<id),"bad stable port mapping",q);
            f.ports.push_back(id);f.param_types.push_back(a.at("type"));s.params.push_back(scalar32_type(a.at("type"),q+"/type"));
        }
        out.by_id.emplace(f.id,uint32_t(j));out.functions.push_back(std::move(f));sigs.push_back(std::move(s));
    }
    const std::map<std::string,Op,std::less<>> ops={{"const",Op::Const},{"const_int",Op::ConstInt},
        {"load",Op::Load},{"bind",Op::Bind},{"unbind",Op::Unbind},{"dup",Op::Dup},{"pop",Op::Pop},{"prim",Op::Prim},
        {"int_binary",Op::IntBinary},{"bit_binary",Op::BitBinary},{"bit_unary",Op::BitUnary},{"shift",Op::Shift},
        {"int_compare",Op::IntCompare},{"cast_int",Op::CastInt},{"call",Op::Call},{"jump",Op::Jump},{"jump_false",Op::JumpFalse},{"end",Op::End}};
    std::vector<std::vector<uint32_t>> callers(defs.size());std::vector<size_t> dependencies(defs.size());
    size_t total=0;
    for(size_t j=0;j<defs.size();++j){
        auto& f=out.functions[j];auto p="$/functions/"+std::to_string(j)+"/code";
        const auto& code=array(defs[j].at("code"),p);
        resource(!code.empty()&&code.size()<=MAX_FN_CODE&&code.size()<=MAX_TOTAL_CODE-total,"schema2 code bound",p);total+=code.size();
        for(size_t pc=0;pc<code.size();++pc){
            auto q=p+"/"+std::to_string(pc);auto& row=code[pc];
            ir(row.is_object()&&row.contains("op"),"missing opcode",q);
            auto name=string(row.at("op"),q+"/op");auto which=ops.find(name);ir(which!=ops.end(),"unsupported schema2 opcode",q);
            Instruction i;i.op=which->second;
            std::set<std::string,std::less<>> mandatory={"pc","op","a","b","path"};
            if(i.op==Op::Const||i.op==Op::ConstInt)mandatory.insert("literal");
            if(i.op==Op::Prim)mandatory.insert("primitive");
            if(i.op==Op::Call)mandatory.insert("edges");
            if(i.op==Op::IntBinary||i.op==Op::BitBinary||i.op==Op::BitUnary||i.op==Op::Shift||i.op==Op::IntCompare)mandatory.insert("operator");
            if(i.op==Op::IntBinary)mandatory.insert("overflow");
            if(i.op==Op::Shift)mandatory.insert("count_policy");
            if(i.op==Op::CastInt){mandatory.insert("to");mandatory.insert("mode");}
            fieldset(row,mandatory,q);ir(integer(row.at("pc"),q+"/pc")==int64_t(pc),"noncanonical PC",q);
            i.a=i32(row.at("a"),q+"/a");i.b=i32(row.at("b"),q+"/b");i.path=string(row.at("path"),q+"/path");
            ir(i.path.starts_with("$"),"invalid source path",q);resource(i.path.size()<=16384,"source path bound",q);
            auto zero=[&](bool a,bool b){ir((!a||i.a==0)&&(!b||i.b==0),"noncanonical unused operand",q);};
            auto opname=[&](std::initializer_list<std::string_view> valid){
                i.text=string(row.at("operator"),q+"/operator");
                ir(std::find(valid.begin(),valid.end(),i.text)!=valid.end(),"invalid integer operator",q);
            };
            auto mode=[&](std::string_view key){
                auto v=string(row.at(key),q+"/"+std::string(key));
                ir(v=="checked"||v=="wrap","invalid explicit integer policy",q);i.a=v=="wrap"?1:0;
            };
            switch(i.op){
            case Op::Const:
                zero(true,true);ir(row.at("literal").is_bool()||(mixed&&row.at("literal").is_int()),"ordinary literal outside scalar wire profile",q);i.literal=row.at("literal");break;
            case Op::ConstInt:{
                zero(true,true);auto& l=row.at("literal");fields(l,{"type","bits_hex"},q);
                auto k=scalar32_type(l.at("type"),q);ir(sint(k),"typed int literal expected",q);
                auto t=integer_type(l.at("type"));ir(t&&valid_hex_bits(l.at("bits_hex"),*t),"invalid canonical bits_hex",q);
                i.literal=l;break;
            }
            case Op::Load:case Op::Bind:case Op::Unbind:
                zero(false,true);ir(i.a>=0&&size_t(i.a)<f.locals.size(),"invalid local slot",q);break;
            case Op::Dup:case Op::Pop:case Op::End:zero(true,true);break;
            case Op::Jump:case Op::JumpFalse:zero(false,true);ir(i.a>=0&&size_t(i.a)<=code.size(),"invalid jump address",q);break;
            case Op::Prim:{
                auto n=string(row.at("primitive"),q);
                static const std::map<std::string,Prim,std::less<>> legacy={
                    {"add",Prim::Add},{"sub",Prim::Sub},{"mul",Prim::Mul},{"div",Prim::Div},{"mod",Prim::Mod},
                    {"eq",Prim::Eq},{"ne",Prim::Ne},{"lt",Prim::Lt},{"le",Prim::Le},{"gt",Prim::Gt},{"ge",Prim::Ge},
                    {"select",Prim::Select}};
                auto z=legacy.find(n);
                ir((n=="and"&&i.a==int(Prim::And)&&i.b==2)||(n=="or"&&i.a==int(Prim::Or)&&i.b==2)||
                   (n=="not"&&i.a==int(Prim::Not)&&i.b==1)||
                   (mixed&&z!=legacy.end()&&i.a==int(z->second)&&i.b==(z->second==Prim::Select?3:2)),
                   "scalar primitive/ordinal/arity mismatch",q);break;
            }
            case Op::IntBinary:zero(true,true);opname({"add","sub","mul","div","mod"});mode("overflow");break;
            case Op::BitBinary:zero(true,true);opname({"and","or","xor"});break;
            case Op::BitUnary:zero(true,true);opname({"not"});break;
            case Op::Shift:zero(true,true);opname({"shl","lshr","ashr"});ir(row.at("count_policy")==Json("checked"),"shift count must be checked",q);break;
            case Op::IntCompare:zero(true,true);opname({"eq","ne","lt","le","gt","ge"});break;
            case Op::CastInt:zero(true,true);mode("mode");ir(sint(scalar32_type(row.at("to"),q)),"integer cast target",q);i.literal=row.at("to");break;
            case Op::Call:{
                ir(i.a>=0&&size_t(i.a)<out.functions.size(),"invalid call target",q);
                auto n=sigs[size_t(i.a)].params.size();auto& es=array(row.at("edges"),q);
                ir(i.b>=0&&size_t(i.b)==n&&es.size()==n,"call arity mismatch",q);
                std::vector<bool> seen(n,false);for(auto& e:es){auto x=index(e,n,q);ir(!seen[x],"duplicate port binding",q);seen[x]=true;i.edges.push_back(x);}
                callers[size_t(i.a)].push_back(uint32_t(j));++dependencies[j];break;
            }
            default:throw Error("E_IR","unsupported schema2 instruction",q);
            }
            f.code.push_back(std::move(i));
        }
    }
    // Current published pure schema2 profile excludes recursive call graph,
    // including unreachable calls. Future VM profile can lift this with
    // explicit stack semantics; native target still independently checks.
    std::deque<size_t> acyclic;for(size_t i=0;i<dependencies.size();++i)if(!dependencies[i])acyclic.push_back(i);
    size_t done=0;while(!acyclic.empty()){auto n=acyclic.front();acyclic.pop_front();++done;for(auto caller:callers[n])if(--dependencies[caller]==0)acyclic.push_back(caller);}
    ir(mixed||done==defs.size(),"recursive schema2 profile call graph unsupported","$/functions");
    size_t work=0;
    for(size_t j=0;j<out.functions.size();++j){
        auto& f=out.functions[j];auto n=f.code.size();std::vector<std::optional<ScalarState>> states(n);
        std::vector<bool> queued(n,false);std::deque<size_t> queue;
        ScalarState first;first.locals.resize(f.locals.size(),SKind::Unset);
        std::copy(sigs[j].params.begin(),sigs[j].params.end(),first.locals.begin());
        std::vector<SKind> slot_types=first.locals;
        states[0]=first;queue.push_back(0);queued[0]=true;size_t cells=first.locals.size();bool saw_end=false;
        auto cost=[&](size_t k){resource(k<=MAX_ANALYSIS_WORK-work,"schema2 analysis work bound",f.id);work+=k;};
        auto transfer=[&](size_t pc,ScalarState& s,bool derive){
            auto& i=f.code[pc];auto& q=i.path;
            auto pop=[&](){ir(!s.stack.empty(),"schema2 stack underflow",q);auto k=s.stack.back();s.stack.pop_back();return k;};
            auto typed=[&](SKind kind){ir(sint(kind),"exact integer operand required",q);if(derive)i.checked_operand_type=scalar32_json(kind);};
            std::vector<size_t> next{pc+1};
            switch(i.op){
            case Op::Const:s.stack.push_back(i.literal.is_bool()?SKind::Bool:SKind::I64);break;
            case Op::ConstInt:s.stack.push_back(scalar32_type(i.literal.at("type"),q));break;
            case Op::Load:ir(s.locals[i.a]!=SKind::Unset,"load uninitialized local",q);s.stack.push_back(s.locals[i.a]);break;
            case Op::Bind:{auto k=pop();ir(slot_types[i.a]==SKind::Unset||slot_types[i.a]==k,"fixed local type changed",q);slot_types[i.a]=k;s.locals[i.a]=k;break;}
            case Op::Unbind:s.locals[i.a]=SKind::Unset;break;
            case Op::Dup:ir(!s.stack.empty(),"dup empty stack",q);s.stack.push_back(s.stack.back());break;
            case Op::Pop:(void)pop();break;
            case Op::Prim:{
                auto op=Prim(i.a);
                if(op==Prim::And||op==Prim::Or||op==Prim::Not){
                    ir(pop()==SKind::Bool,"boolean operand required",q);
                    if(i.b==2)ir(pop()==SKind::Bool,"boolean operand required",q);
                    s.stack.push_back(SKind::Bool);
                }else if(op==Prim::Select){
                    auto no=pop(),yes=pop();ir(no==yes&&pop()==SKind::Bool,"scalar select type mismatch",q);
                    s.stack.push_back(yes);
                }else{
                    auto right=pop(),left=pop();
                    ir(left==right&&((op==Prim::Eq||op==Prim::Ne)||left==SKind::I64),"legacy primitive type mismatch",q);
                    s.stack.push_back(op==Prim::Add||op==Prim::Sub||op==Prim::Mul||op==Prim::Div||op==Prim::Mod?SKind::I64:SKind::Bool);
                }break;
            }
            case Op::IntBinary:case Op::BitBinary:case Op::IntCompare:{
                auto right=pop(),left=pop();typed(left);ir(right==left,"exact integer operand mismatch",q);
                s.stack.push_back(i.op==Op::IntCompare?SKind::Bool:left);break;
            }
            case Op::BitUnary:{auto v=pop();typed(v);s.stack.push_back(v);break;}
            case Op::Shift:{
                auto count=pop(),v=pop();typed(v);ir(count==SKind::U32&&(i.text!="ashr"||v==SKind::I32||v==SKind::I64),"invalid signedness or shift count type",q);s.stack.push_back(v);break;
            }
            case Op::CastInt:{auto v=pop();typed(v);s.stack.push_back(scalar32_type(i.literal,q));break;}
            case Op::Call:{
                auto ni=size_t(i.b);ir(ni<=s.stack.size(),"call stack underflow",q);
                auto base=s.stack.size()-ni;auto& sig=sigs[size_t(i.a)];
                for(size_t k=0;k<ni;++k)ir(s.stack[base+k]==sig.params.at(i.edges[k]),"call stable port type mismatch",q);
                s.stack.resize(base);s.stack.push_back(sig.returns);break;
            }
            case Op::Jump:next={size_t(i.a)};break;
            case Op::JumpFalse:ir(pop()==SKind::Bool,"branch condition must be Bool",q);next={pc+1,size_t(i.a)};break;
            case Op::End:ir(s.stack.size()==1&&pop()==sigs[j].returns,"exact return stack/type",q);next.clear();saw_end=true;break;
            default:throw Error("E_IR","unverified schema2 op",q);
            }
            resource(s.stack.size()<=MAX_STACK,"schema2 operand bound",q);return next;
        };
        while(!queue.empty()){
            auto pc=queue.front();queue.pop_front();queued[pc]=false;ScalarState s=*states[pc];cost(s.locals.size()+s.stack.size()+1);
            for(auto target:transfer(pc,s,false)){
                ir(target<n,"reachable fallthrough",f.code[pc].path);cost(s.locals.size()+s.stack.size()+1);bool changed=false;
                if(!states[target]){auto size=s.locals.size()+s.stack.size();resource(size<=MAX_STATE_CELLS-cells,"schema2 state storage bound",f.id);cells+=size;states[target]=s;changed=true;}
                else{
                    auto& old=*states[target];ir(old.stack==s.stack,"typed stack mismatch at join",f.id);
                    for(size_t l=0;l<old.locals.size();++l){
                        auto a=old.locals[l],b=s.locals[l];ir(a==b||a==SKind::Unset||b==SKind::Unset,"local type mismatch at join",f.id);
                        if(a!=b&&a!=SKind::Unset){old.locals[l]=SKind::Unset;changed=true;}
                    }
                }
                if(changed&&!queued[target]){queue.push_back(target);queued[target]=true;}
            }
        }
        ir(saw_end,"schema2 no reachable end",f.id);
        for(size_t pc=0;pc<n;++pc)if(states[pc]){auto s=*states[pc];cost(s.locals.size()+s.stack.size()+1);(void)transfer(pc,s,true);}
    }
    return out;
}
}
Program load_selfhost_ir(const Json& descriptor){
    // JSON/Unicode/size checks are transport only; no Bind source checker.
    Size z;measure(descriptor,z,"$");
    if(descriptor.is_object()&&descriptor.contains("schema")){
        if(descriptor.at("schema")==Json(2))return load_scalar(descriptor,false);
        if(descriptor.at("schema")==Json(4))return load_scalar(descriptor,true);
        if(descriptor.at("schema")==Json(5))return load_checked_ir_v5(descriptor);
    }
    Loaded loaded;read_headers(loaded,descriptor);read_code(loaded,descriptor);catalog_shapes(loaded);
    size_t work=0;
    for(size_t i=0;i<loaded.program.functions.size();++i)verify_cfg(loaded,i,work);
    verify_effects(loaded);
    return std::move(loaded.program);
}
} // namespace bind
