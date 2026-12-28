#include "selfhost_ir.hpp"
#include "frontend_detail.hpp" // generic JSON transport limits only
#include <algorithm>
#include <array>
#include <deque>
#include <limits>
#include <optional>
#include <set>

namespace bind {
namespace {
constexpr size_t MAX_FUNCTIONS=4096,MAX_LOCALS=4096,MAX_FN_CODE=20000,
                 MAX_TOTAL_CODE=200000,MAX_STACK=16384,MAX_STATE_CELLS=16'000'000,
                 MAX_ANALYSIS_WORK=200'000'000;
void ir(bool condition,const std::string& message,const std::string& path){
    if(!condition)throw Error("E_IR",message,path);
}
void supported(bool condition,const std::string& message,const std::string& path){
    if(!condition)throw Error("E_UNSUPPORTED",message,path);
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
void exact_bool(const Json& j,bool value,const std::string& p){
    ir(j.is_bool(),"expected exact boolean",p);supported(j.as_bool()==value,"unsupported capability metadata",p);
}
std::vector<std::string> ids(const Json& j,const std::string& p,size_t limit){
    const auto& a=array(j,p);resource(a.size()<=limit,"identity count limit",p);
    std::vector<std::string> out;out.reserve(a.size());
    std::set<std::string,std::less<>> seen;
    for(size_t i=0;i<a.size();++i){
        auto v=identifier(a[i],p+"/"+std::to_string(i));ir(seen.insert(v).second,"duplicate stable ID",p);out.push_back(std::move(v));
    }return out;
}
enum class Kind:uint8_t { Undefined, Any, Unit, I64, Bool, Text, List, Record };
Kind type_kind(const Json& t,const std::string& p,size_t depth,size_t& nodes){
    resource(depth<=128&&++nodes<=16384,"type descriptor resource limit",p);
    if(t.is_text()){
        auto& name=t.as_text();
        if(name=="any")return Kind::Any;
        if(name=="unit")return Kind::Unit;
        if(name=="i64")return Kind::I64;
        if(name=="bool")return Kind::Bool;
        if(name=="text")return Kind::Text;
        throw Error("E_UNSUPPORTED","unverified type outside data-only IR subset: "+name,p);
    }
    ir(t.is_object()&&t.as_object().size()==1,"invalid type descriptor",p);
    if(t.contains("list")){(void)type_kind(t.at("list"),p+"/list",depth+1,nodes);return Kind::List;}
    if(t.contains("record")){
        ir(t.at("record").is_object(),"invalid record type",p);
        for(auto& [k,item]:t.at("record").as_object()){
            ir(!k.empty(),"empty record type field",p);(void)type_kind(item,p+"/record/"+k,depth+1,nodes);
        }return Kind::Record;
    }
    throw Error("E_UNSUPPORTED","unverified composite type outside data-only IR subset",p);
}
Kind type_kind(const Json& t,const std::string& p){
    Size z;measure(t,z,p,0,16384,1024*1024);size_t nodes=0;return type_kind(t,p,0,nodes);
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
    supported(op!=Op::Closure&&op!=Op::Invoke&&op!=Op::Emit&&op!=Op::Wait&&op!=Op::Spawn&&
              op!=Op::Join&&op!=Op::AtomicBegin&&op!=Op::AtomicEnd&&op!=Op::ForeignCall,
              "operation not verified by initial pure IR loader",p);
    return op;
}
struct Signature {std::vector<Kind> params;Kind result=Kind::Any;};
struct Loaded {Program program;std::vector<Signature> signatures;};
void read_headers(Loaded& out,const Json& j){
    fields(j,{"schema","entry","functions","imports"},"$");
    ir(integer(j.at("schema"),"$/schema")==1,"unsupported IR transport schema","$/schema");
    supported(array(j.at("imports"),"$/imports").empty(),"foreign imports not verified by pure IR loader","$/imports");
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
        supported(array(d.at("type_params"),p+"/type_params").empty(),"generic IR not verified by initial loader",p);
        supported(integer(d.at("effect_mask"),p+"/effect_mask")==0,"effectful IR not admitted",p);
        exact_bool(d.at("requires_atomic"),false,p+"/requires_atomic");
        exact_bool(d.at("may_pause"),false,p+"/may_pause");
        f.locals=ids(d.at("locals"),p+"/locals",MAX_LOCALS);
        f.exits=ids(d.at("exits"),p+"/exits",MAX_LOCALS);ir(!f.exits.empty(),"empty exit ports",p);
        f.returns=d.at("returns");Signature sig;sig.result=type_kind(f.returns,p+"/returns");
        ir(d.at("ports").is_array(),"expected array",p+"/ports");
        const auto& ports=d.at("ports").as_array();
        ir(ports.size()<=f.locals.size(),"parameter slots exceed locals",p);
        for(size_t k=0;k<ports.size();++k){
            auto q=p+"/ports/"+std::to_string(k);const auto& port=ports[k];
            fields(port,{"id","slot","type"},q);
            auto id=identifier(port.at("id"),q+"/id");
            ir(integer(port.at("slot"),q+"/slot")==int64_t(k)&&id==f.locals[k],"bad parameter-local mapping",q);
            ir(k==0||f.ports.back()<id,"parameter IDs not unique and sorted",q);
            f.ports.push_back(std::move(id));sig.params.push_back(type_kind(port.at("type"),q+"/type"));
            f.param_types.push_back(port.at("type"));
        }
        out.program.by_id.emplace(f.id,uint32_t(i));out.program.functions.push_back(std::move(f));
        out.signatures.push_back(std::move(sig));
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
            if(i.op==Op::Const||i.op==Op::Record)mandatory.insert("literal");
            if(i.op==Op::Call)mandatory.insert("edges");
            if(i.op==Op::Prim)mandatory.insert("primitive");
            fieldset(row,mandatory,q);
            ir(integer(row.at("pc"),q+"/pc")==int64_t(pc),"noncanonical instruction PC",q);
            i.a=i32(row.at("a"),q+"/a");i.b=i32(row.at("b"),q+"/b");
            i.path=string(row.at("path"),q+"/path");
            ir(i.path.starts_with("$"),"invalid source location metadata",q);
            resource(i.path.size()<=16384,"source path limit",q);
            auto require_zero=[&](bool a,bool b){ir((!a||i.a==0)&&(!b||i.b==0),"noncanonical unused instruction operand",q);};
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
                supported(spec.pure,"stateful primitive not verified by pure IR loader",q);break;
            }
            case Op::Call:{
                ir(i.a>=0&&size_t(i.a)<out.program.functions.size(),"invalid call target",q);
                auto n=out.program.functions[i.a].ports.size();
                ir(row.at("edges").is_array(),"expected array",q+"/edges");
                const auto& edges=row.at("edges").as_array();
                ir(i.b>=0&&size_t(i.b)==n&&edges.size()==n,"wrong call slot count",q);
                std::vector<bool> used(n,false);
                for(auto& edge:edges){auto e=index(edge,n,q+"/edges");ir(!used[e],"duplicate call slot",q);used[e]=true;i.edges.push_back(e);}
                break;
            }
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
bool compatible(Kind value,Kind expected){return value==Kind::Any||expected==Kind::Any||value==expected;}
Kind merge(Kind a,Kind b){return a==b?a:Kind::Any;}
struct State {std::vector<Kind> stack,locals;};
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
    default:throw Error("E_UNSUPPORTED","unverified primitive",p);
    }
}
struct Flow {std::array<size_t,2> next{};unsigned count=0;bool end=false;};
Flow transfer(const Loaded& loaded,size_t fid,size_t pc,State& s,bool diagnostics){
    const auto& f=loaded.program.functions[fid];const auto& i=f.code[pc];const auto& path=i.path;
    auto take=[&](size_t n){
        ir(n<=s.stack.size(),"operand stack underflow",path);
        auto begin=s.stack.end()-n;std::vector<Kind> values(begin,s.stack.end());s.stack.erase(begin,s.stack.end());return values;
    };
    auto pop=[&](){ir(!s.stack.empty(),"operand stack underflow",path);auto result=s.stack.back();s.stack.pop_back();return result;};
    auto push=[&](Kind k){resource(s.stack.size()<MAX_STACK,"operand stack bound",path);s.stack.push_back(k);};
    Flow flow{{pc+1,0},1,false};
    switch(i.op){
    case Op::Const:push(constant_kind(i.literal));break;
    case Op::Load:{
        auto k=s.locals[size_t(i.a)];
        if(diagnostics)ir(k!=Kind::Undefined,"load of possibly uninitialized local",path);
        push(k==Kind::Undefined?Kind::Any:k);break;
    }
    case Op::Bind:{
        auto value=pop();auto& slot=s.locals[size_t(i.a)];
        // IR has dense local identities, not source-level declared local
        // types. Rebinding a Value is safe; later typed primitive/call/exit
        // boundaries check the resulting category. Source-level rebinding
        // admissibility belongs to the independent Bind checker.
        slot=value;break;
    }
    case Op::Unbind:s.locals[size_t(i.a)]=Kind::Undefined;break;
    case Op::List:(void)take(size_t(i.a));push(Kind::List);break;
    case Op::Record:(void)take(size_t(i.a));push(Kind::Record);break;
    case Op::Prim:push(primitive_result(Prim(i.a),take(size_t(i.b)),diagnostics,path));break;
    case Op::Call:{
        auto values=take(i.edges.size());const auto& sig=loaded.signatures[size_t(i.a)];
        for(size_t j=0;j<values.size();++j)expected(values[j],sig.params[i.edges[j]],diagnostics,path);
        auto& callee=loaded.program.functions[size_t(i.a)];
        push(callee.exits.size()==1&&callee.exits.front()=="value"?sig.result:Kind::Record);break;
    }
    case Op::Jump:flow.next[0]=size_t(i.a);break;
    case Op::JumpFalse:
        expected(pop(),Kind::Bool,diagnostics,path);flow.next[1]=size_t(i.a);flow.count=2;break;
    case Op::End:
        ir(s.stack.size()==1,"end requires exactly one result on operand stack",path);
        expected(pop(),loaded.signatures[fid].result,diagnostics,path);flow.count=0;flow.end=true;break;
    case Op::Dup:ir(!s.stack.empty(),"operand stack underflow",path);push(s.stack.back());break;
    case Op::Pop:(void)pop();break;
    default:throw Error("E_UNSUPPORTED","unverified opcode",path);
    }
    return flow;
}
void verify_cfg(const Loaded& loaded,size_t fid,size_t& work){
    const auto& f=loaded.program.functions[fid];auto n=f.code.size();
    std::vector<std::optional<State>> states(n);std::deque<size_t> queue;
    std::vector<bool> in_queue(n,false);
    State initial;initial.locals.assign(f.locals.size(),Kind::Undefined);
    const auto& params=loaded.signatures[fid].params;
    std::copy(params.begin(),params.end(),initial.locals.begin());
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
            for(size_t j=0;j<to.stack.size();++j){auto k=merge(to.stack[j],from.stack[j]);if(k!=to.stack[j]){to.stack[j]=k;changed=true;}}
            for(size_t j=0;j<to.locals.size();++j){
                auto k=(to.locals[j]==Kind::Undefined||from.locals[j]==Kind::Undefined)?Kind::Undefined:merge(to.locals[j],from.locals[j]);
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
        (void)transfer(loaded,fid,pc,state,true);
    }
}
}
Program load_selfhost_ir(const Json& descriptor){
    // JSON/Unicode/size checks are transport only; no Bind source checker.
    Size z;measure(descriptor,z,"$");
    Loaded loaded;read_headers(loaded,descriptor);read_code(loaded,descriptor);
    size_t work=0;
    for(size_t i=0;i<loaded.program.functions.size();++i)verify_cfg(loaded,i,work);
    return std::move(loaded.program);
}
} // namespace bind
