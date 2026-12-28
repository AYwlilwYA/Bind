#include "aot.hpp"
#include "digest.hpp"
#include <algorithm>
#include <deque>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <limits>
#include <sstream>
#include <system_error>
#include <sys/wait.h>
#include <unistd.h>
#include <cerrno>

namespace bind {
namespace {
namespace fs = std::filesystem;

[[noreturn]] void reject(const Instruction& i, std::string why) {
    throw Error("E_UNSUPPORTED", std::move(why), i.path);
}
[[noreturn]] void invalid(const Instruction& i, std::string why) {
    throw Error("E_IR", std::move(why), i.path);
}

// Emit every byte as a fixed-width octal escape. No user name, text, source
// path, or JSON token can become C++ code or escape its literal.
std::string quoted(std::string_view s) {
    std::ostringstream out;
    out << '"';
    for (unsigned char ch : s)
        out << '\\' << std::oct << std::setw(3) << std::setfill('0') << unsigned(ch);
    out << '"';
    return out.str();
}
std::string text(std::string_view s) {
    return "std::string(" + quoted(s) + ", " + std::to_string(s.size()) + ")";
}
std::string literal_view(std::string_view s) {
    return "std::string_view("+quoted(s)+", "+std::to_string(s.size())+")";
}
std::string string_list(const std::vector<std::string>& items) {
    std::string result = "{";
    for (size_t i=0;i<items.size();++i) {
        if (i) result += ", ";
        result += text(items[i]);
    }
    return result + "}";
}
std::string indices(const std::vector<uint32_t>& items) {
    std::string result = "{";
    for (size_t i=0;i<items.size();++i) {
        if (i) result += ", ";
        result += std::to_string(items[i]);
    }
    return result + "}";
}
std::string capture_indices(const std::vector<int32_t>& items) {
    std::string result = "{";
    for(size_t i=0;i<items.size();++i){if(i)result+=", ";result+=std::to_string(items[i]);}
    return result+"}";
}
std::string symbol(size_t id) { return "bind_aot_fn_" + std::to_string(id); }
std::string label(size_t pc) { return "L" + std::to_string(pc); }
std::string slot(size_t index) { return "stack["+std::to_string(index)+"]"; }

std::string prim_enum(Prim p) {
    switch(p) {
#define BIND_OP(x) case Prim::x: return "bind::Prim::" #x;
        BIND_OP(Add) BIND_OP(Sub) BIND_OP(Mul) BIND_OP(Div) BIND_OP(Mod)
        BIND_OP(Eq) BIND_OP(Ne) BIND_OP(Lt) BIND_OP(Le) BIND_OP(Gt) BIND_OP(Ge)
        BIND_OP(And) BIND_OP(Or) BIND_OP(Not) BIND_OP(Select) BIND_OP(Len) BIND_OP(Get)
        BIND_OP(Append) BIND_OP(Remove) BIND_OP(Concat) BIND_OP(IsList) BIND_OP(IsRecord)
        BIND_OP(Alloc) BIND_OP(Read) BIND_OP(Write) BIND_OP(ContextId)
        BIND_OP(GroupNew) BIND_OP(GroupClose) BIND_OP(GroupCancel) BIND_OP(Now) BIND_OP(CellRead) BIND_OP(CellWrite)
        BIND_OP(Keys) BIND_OP(Has) BIND_OP(Put) BIND_OP(DropKey) BIND_OP(IsI64) BIND_OP(IsBool) BIND_OP(IsText) BIND_OP(IsUnit) BIND_OP(IsRef)
        BIND_OP(Slice) BIND_OP(I64Text) BIND_OP(TextI64) BIND_OP(TextBytes) BIND_OP(BytesText) BIND_OP(JsonText) BIND_OP(TextJson) BIND_OP(JoinText)
#undef BIND_OP
    }
    throw Error("E_IR","unknown primitive in AOT IR");
}
bool integer_binary(Prim p){
    switch(p){case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:
    case Prim::Lt:case Prim::Le:case Prim::Gt:case Prim::Ge:return true;default:return false;}
}

struct Shape { size_t required, consumed, produced; };
size_t nonneg(int32_t v, const Instruction& i) {
    if(v<0) invalid(i,"negative instruction operand");
    return size_t(v);
}
std::vector<std::string> record_names(const Instruction& i) {
    if(!i.literal.is_array()) invalid(i,"record instruction must contain field list");
    std::vector<std::string> names;
    for(const auto& j:i.literal.as_array()) {
        if(!j.is_text()) invalid(i,"record field ID must be text");
        names.push_back(j.as_text());
    }
    return names;
}
Shape shape(const Program& p,const Function& f,const Instruction& i,bool scheduled=false) {
    switch(i.op) {
    case Op::Const: return {0,0,1};
    case Op::Load: case Op::Bind: case Op::Unbind:
        if(nonneg(i.a,i)>=f.locals.size()) invalid(i,"invalid local slot");
        if(i.op==Op::Load) return {0,0,1};
        if(i.op==Op::Bind) return {1,1,0};
        return {0,0,0};
    case Op::List: { auto n=nonneg(i.a,i); return {n,n,1}; }
    case Op::Record: { auto n=record_names(i).size(); return {n,n,1}; }
    case Op::Prim: {
        auto primitive=static_cast<Prim>(i.a);
        (void)prim_enum(primitive);
        if(!scheduled && (primitive==Prim::GroupNew || primitive==Prim::GroupClose || primitive==Prim::GroupCancel ||
           primitive==Prim::Now || primitive==Prim::CellRead || primitive==Prim::CellWrite))
            reject(i,"AOT v0 rejects scheduler/shared-cell primitives");
        auto n=nonneg(i.b,i); return {n,n,1};
    }
    case Op::Call: {
        auto target=nonneg(i.a,i);
        if(target>=p.functions.size()) invalid(i,"invalid direct call target");
        auto n=p.functions[target].ports.size();
        if(i.edges.size()!=n) invalid(i,"call edge arity mismatch");
        std::vector<bool> seen(n);
        for(auto edge:i.edges) { if(edge>=n || seen[edge]) invalid(i,"invalid call edge permutation"); seen[edge]=true; }
        return {n,n,1};
    }
    case Op::Closure: {
        auto t=nonneg(i.a,i);if(t>=p.functions.size() || i.refs.size()!=i.edges.size())invalid(i,"invalid closure capture layout");
        std::vector<bool> seen(p.functions[t].ports.size());
        for(size_t j=0;j<i.edges.size();++j){
            auto edge=i.edges[j];
            if(edge>=seen.size()||seen[edge]||i.refs[j]<-1||
               (i.refs[j]>=0&&size_t(i.refs[j])>=f.locals.size()))invalid(i,"invalid closure capture edge");
            seen[edge]=true;
        }
        return {i.edges.size(),i.edges.size(),1};
    }
    case Op::Invoke:{auto n=record_names(i).size()+1;return {n,n,1};}
    case Op::ForeignCall:{
        if(!scheduled)reject(i,"synchronous AOT rejects foreign host capability; use --scheduler");
        auto target=nonneg(i.a,i);if(target>=p.imports.size())invalid(i,"invalid foreign import target");
        auto n=p.imports[target].ports.size();if(n!=nonneg(i.b,i)||n!=i.edges.size())invalid(i,"foreign binding arity mismatch");
        std::vector<bool> seen(n);for(auto edge:i.edges){if(edge>=n||seen[edge])invalid(i,"invalid foreign argument edge");seen[edge]=true;}
        return {n,n,1};
    }
    case Op::Emit:case Op::Wait:case Op::Spawn:case Op::Join:case Op::AtomicBegin:case Op::AtomicEnd: {
        if(!scheduled)reject(i,"synchronous AOT rejects scheduler/atomic activations; use --scheduler");
        auto dest=[&](int32_t slot,bool optional=false){
            if(optional&&slot==-1)return;
            if(nonneg(slot,i)>=f.locals.size())invalid(i,"invalid resume slot");
        };
        switch(i.op){
        case Op::Emit:{if(i.a!=0&&i.a!=1)invalid(i,"invalid emit target flag");size_t n=1+size_t(i.a);return {n,n,0};}
        case Op::Wait:{dest(i.a);if(i.b!=0&&i.b!=1)invalid(i,"invalid timeout flag");size_t n=size_t(i.b);return {n,n,0};}
        case Op::Spawn:{
            auto target=nonneg(i.a,i);if(target>=p.functions.size())invalid(i,"invalid spawn target");dest(i.b,true);
            size_t n=p.functions[target].ports.size();if(n!=i.edges.size())invalid(i,"spawn edge arity mismatch");
            std::vector<bool> seen(n);for(auto edge:i.edges){if(edge>=n||seen[edge])invalid(i,"invalid spawn edge");seen[edge]=true;}
            return {n+1,n+1,0};
        }
        case Op::Join:dest(i.a);return {1,1,0};
        case Op::AtomicBegin:case Op::AtomicEnd:return {0,0,0};
        default:invalid(i,"invalid scheduler operation");
        }
    }
    case Op::Jump: return {0,0,0};
    case Op::JumpFalse: return {1,1,0};
    case Op::End:
        if(nonneg(i.a,i)>=f.exits.size()) invalid(i,"invalid end reason index");
        return {1,1,0};
    case Op::Dup: return {1,0,1};
    case Op::Pop: return {1,1,0};
    }
    invalid(i,"unknown instruction in AOT IR");
}

struct StackLayout { std::vector<int64_t> heights; size_t maximum; };
StackLayout stack_layout(const Program& p,const Function& f,bool scheduled=false) {
    if(f.code.empty() || f.ports.size()>f.locals.size()) throw Error("E_IR","invalid AOT function layout",f.id);
    std::vector<Shape> shapes;
    for(const auto& i:f.code) {
        shapes.push_back(shape(p,f,i,scheduled)); // also reject unsupported unreachable instructions
        if((i.op==Op::Jump || i.op==Op::JumpFalse) && nonneg(i.a,i)>f.code.size())
            invalid(i,"branch target outside function");
    }
    StackLayout result{std::vector<int64_t>(f.code.size(),-1),0};
    std::deque<size_t> pending{0};
    result.heights[0]=0;
    while(!pending.empty()) {
        const auto pc=pending.front();pending.pop_front();const auto& i=f.code[pc];auto s=shapes[pc];
        size_t h=size_t(result.heights[pc]);
        if(h<s.required) invalid(i,"AOT stack underflow");
        size_t after=h-s.consumed+s.produced;
        result.maximum=std::max({result.maximum,h,after});
        if(result.maximum>1'000'000) invalid(i,"AOT operand stack layout exceeds limit");
        auto propagate=[&](size_t q) {
            if(q>=f.code.size()) invalid(i,"reachable fallthrough without end");
            if(result.heights[q]<0) {result.heights[q]=int64_t(after);pending.push_back(q);}
            else if(size_t(result.heights[q])!=after) invalid(i,"inconsistent operand stack heights at control join");
        };
        if(i.op==Op::End) continue;
        if(i.op==Op::Jump || i.op==Op::JumpFalse) propagate(size_t(i.a));
        if(i.op!=Op::Jump) propagate(pc+1);
    }
    return result;
}

std::string value_literal(const Json& value) {
    // Use immutable constants initialized once in the native artifact's load.
    // Scalar literals directly construct values; collection literals use the
    // common finite value transport parser, never an IR interpreter.
    if(value.is_null()) return "bind::Value::unit()";
    if(value.is_bool()) return std::string("bind::Value::boolean(")+(value.as_bool()?"true":"false")+")";
    if(value.is_int()) {
        auto i=value.as_int();
        if(i==std::numeric_limits<int64_t>::min()) return "bind::Value::i64(INT64_MIN)";
        return i<0?"bind::Value::i64(-INT64_C("+std::to_string(-i)+"))":"bind::Value::i64(INT64_C("+std::to_string(i)+"))";
    }
    if(value.is_text()) return "bind::Value::text("+text(value.as_text())+")";
    return "bind::from_json(bind::parse("+text(dump(value))+"))";
}

void emit_function(std::ostream& out,const Program& p,size_t fid,const StackLayout& layout,size_t constant_base) {
    const auto& f=p.functions[fid];
    out << "[[gnu::noinline]] static bind::Value " << symbol(fid) << "(bind::aot::State& s, bind::aot::DenseArgs arguments,bind::aot::Captures captures) {\n";
    out << "  bind::aot::Frame frame(s,"<<fid<<",std::move(arguments),std::move(captures));\n";
    out << "  std::vector<bind::Value> stack(" << std::max<size_t>(1,layout.maximum) << ", bind::Value::unit());\n";
    out << "  goto L0;\n";
    for(size_t pc=0;pc<f.code.size();++pc) {
        const auto constant_index=constant_base;
        if(f.code[pc].op==Op::Const)++constant_base;
        if(layout.heights[pc]<0) continue; // statically unreachable, checked above
        size_t h=size_t(layout.heights[pc]);const auto& i=f.code[pc];
        out << label(pc) << ": {\n    s.tick(" << text(i.path) << ");\n";
        bool terminal=false;
        switch(i.op) {
        case Op::Const:
            out << "    " << slot(h) << "=s.constants["<<constant_index<<"];\n";break;
        case Op::Load: out << "    " << slot(h) << "=frame.load("<<i.a<<");\n";break;
        case Op::Bind: out << "    frame.bind("<<i.a<<",bind::aot::pop(stack,"<<h-1<<"));\n";break;
        case Op::Unbind:out << "    frame.unbind("<<i.a<<");\n";break;
        case Op::List:out << "    "<<slot(h-size_t(i.a))<<"=bind::aot::list(bind::aot::take(stack,"<<h-size_t(i.a)<<","<<i.a<<"));\n";break;
        case Op::Record: {
            auto names=record_names(i);auto base=h-names.size();
            out << "    "<<slot(base)<<"=bind::aot::record("<<string_list(names)<<",bind::aot::take(stack,"<<base<<","<<names.size()<<"));\n";break;
        }
        case Op::Prim: {
            auto base=h-size_t(i.b);
            const auto primitive=static_cast<Prim>(i.a);
            if(integer_binary(primitive)){
                if(i.b!=2)invalid(i,"invalid fixed binary primitive arity");
                // The opcode is compile-time constant here: GCC inlines the
                // shared checked arithmetic, eliminating the generic primitive
                // dispatch and argument-vector allocation for scalar math.
                out << "    "<<slot(base)<<"=bind::checked_binary("<<prim_enum(primitive)<<","<<slot(base)<<","<<slot(base+1)<<");\n"
                    << "    "<<slot(base+1)<<"=bind::Value::unit();\n";
            }else out << "    "<<slot(base)<<"=bind::apply_primitive("<<prim_enum(primitive)<<",bind::aot::take(stack,"<<base<<","<<i.b<<"),s.heap,frame.context);\n";
            break;
        }
        case Op::Call: {
            auto base=h-i.edges.size();
            out << "    auto arguments=bind::aot::permute(bind::aot::take(stack,"<<base<<","<<i.edges.size()<<"),"<<indices(i.edges)<<");\n"
                << "    "<<slot(base)<<"="<<symbol(size_t(i.a))<<"(s,std::move(arguments),{});\n";break;
        }
        case Op::Closure:{
            auto base=h-i.edges.size();
            out<<"    "<<slot(base)<<"=bind::aot::make_closure(frame,"<<i.a<<","<<indices(i.edges)<<","<<capture_indices(i.refs)<<",bind::aot::take(stack,"<<base<<","<<i.edges.size()<<"));\n";break;
        }
        case Op::Invoke:{
            auto names=record_names(i);auto base=h-names.size()-1;
            out<<"    auto args=bind::aot::take(stack,"<<base+1<<","<<names.size()<<");\n"
                <<"    auto closure=bind::aot::pop(stack,"<<base<<");\n"
                <<"    "<<slot(base)<<"=bind::aot::invoke(s,std::move(closure),"<<string_list(names)<<",std::move(args));\n";break;
        }
        case Op::Jump:out<<"    goto "<<label(size_t(i.a))<<";\n";terminal=true;break;
        case Op::JumpFalse:
            out<<"    if(!bind::truth(bind::aot::pop(stack,"<<h-1<<"))) goto "<<label(size_t(i.a))<<";\n";break;
        case Op::End: {
            out<<"    return frame.finish("<<i.a<<",bind::aot::pop(stack,"<<h-1<<"));\n";terminal=true;break;
        }
        case Op::Dup:out<<"    "<<slot(h)<<"="<<slot(h-1)<<";\n";break;
        case Op::Pop:out<<"    (void)bind::aot::pop(stack,"<<h-1<<");\n";break;
        default:reject(i,"AOT operation unsupported");
        }
        if(!terminal) out<<"    goto "<<label(pc+1)<<";\n";
        out<<"  }\n";
    }
    out<<"}\n\n";
}

// One native callback per activation target. The only runtime branch table
// is its resume label. The instruction selection is performed here, not by
// the artifact. A full uninterrupted region follows static native labels.
std::string async_symbol(size_t id){return "bind_resume_fn_"+std::to_string(id);}
void emit_async_function(std::ostream& out,const Program& p,size_t fid,const StackLayout& layout,size_t constant_base){
    const auto& f=p.functions[fid];
    out<<"[[gnu::noinline]] static void "<<async_symbol(fid)<<"(bind::NativeFrame& f) {\n"
       <<"  bind::async_aot::Region region;\n  switch(f.pc()) {\n";
    for(size_t pc=0;pc<f.code.size();++pc)if(layout.heights[pc]>=0)
        out<<"  case "<<pc<<": goto "<<label(pc)<<";\n";
    out<<"  default: throw bind::Error(\"E_IR\",\"invalid native continuation\");\n  }\n";
    for(size_t pc=0;pc<f.code.size();++pc){
        auto constant_index=constant_base;const auto& i=f.code[pc];if(i.op==Op::Const)++constant_base;
        if(layout.heights[pc]<0)continue;
        out<<label(pc)<<": {\n    if(!f.tick("<<pc+1<<","<<literal_view(i.path)<<"))return;\n    region.tick();\n";
        bool terminal=false;
        switch(i.op){
        case Op::Const:out<<"    f.push(constant_pool().at("<<constant_index<<"));\n";break;
        case Op::Load:out<<"    f.push(f.load("<<i.a<<"));\n";break;
        case Op::Bind:out<<"    f.bind("<<i.a<<",f.pop());\n";break;
        case Op::Unbind:out<<"    f.unbind("<<i.a<<");\n";break;
        case Op::List:out<<"    f.push(bind::async_aot::list(f.pop_values("<<i.a<<")));\n";break;
        case Op::Record:{auto names=record_names(i);out<<"    f.push(bind::async_aot::record("<<string_list(names)<<",f.pop_values("<<names.size()<<")));\n";break;}
        case Op::Prim:{
            auto primitive=static_cast<Prim>(i.a);
            if(integer_binary(primitive)){
                if(i.b!=2)invalid(i,"invalid fixed binary primitive arity");
                out<<"    auto right=f.pop();auto left=f.pop();\n    f.push(bind::checked_binary("<<prim_enum(primitive)<<",left,right));\n";
            }else out<<"    if(f.primitive("<<prim_enum(primitive)<<","<<i.b<<"))return;\n";
            break;
        }
        case Op::Call:out<<"    f.call("<<i.a<<","<<indices(i.edges)<<");return;\n";terminal=true;break;
        case Op::Closure:out<<"    f.closure("<<i.a<<","<<indices(i.edges)<<","<<capture_indices(i.refs)<<");\n";break;
        case Op::Invoke:out<<"    f.invoke("<<string_list(record_names(i))<<");return;\n";terminal=true;break;
        case Op::Jump:out<<"    f.jump("<<i.a<<");goto "<<label(size_t(i.a))<<";\n";terminal=true;break;
        case Op::JumpFalse:out<<"    if(!bind::truth(f.pop())){f.jump("<<i.a<<");goto "<<label(size_t(i.a))<<";}\n";break;
        case Op::End:out<<"    f.end("<<i.a<<");return;\n";terminal=true;break;
        case Op::Dup:out<<"    f.dup();\n";break;
        case Op::Pop:out<<"    (void)f.pop();\n";break;
        case Op::Emit:out<<"    f.emit("<<(i.a?"true":"false")<<","<<text(i.text)<<");return;\n";terminal=true;break;
        case Op::Wait:out<<"    f.wait("<<i.a<<","<<(i.b?"true":"false")<<","<<text(i.text)<<");return;\n";terminal=true;break;
        case Op::Spawn:out<<"    f.spawn("<<i.a<<","<<i.b<<","<<indices(i.edges)<<");return;\n";terminal=true;break;
        case Op::Join:out<<"    f.join("<<i.a<<");return;\n";terminal=true;break;
        case Op::AtomicBegin:out<<"    f.atomic_begin();return;\n";terminal=true;break;
        case Op::AtomicEnd:out<<"    f.atomic_end();return;\n";terminal=true;break;
        case Op::ForeignCall:out<<"    f.foreign_call("<<i.a<<","<<indices(i.edges)<<");return;\n";terminal=true;break;
        default:reject(i,"native continuation operation unsupported");
        }
        if(!terminal)out<<"    goto "<<label(pc+1)<<";\n";
        out<<"  }\n";
    }
    out<<"}\n\n";
}

// Bound the generated source before large expansion; this prototype isn't a
// general unbounded large-graph compiler. A separate final byte check covers
// the exact escaped C++ emitted by the generators.
void check_async_size(const Program& p){
    constexpr size_t max_instr=200'000,max_per_function=20'000,max_text=16*1024*1024;
    size_t instructions=0,bytes=0;
    auto add=[&](size_t n){if(n>max_text-bytes)throw Error("E_RESOURCE","native continuation metadata exceeds 16 MiB");bytes+=n;};
    for(const auto& f:p.functions){
        if(f.code.size()>max_per_function||f.code.size()>max_instr-instructions)
            throw Error("E_RESOURCE","native continuation instruction count exceeds compiler limit",f.id);
        instructions+=f.code.size();add(f.id.size());add(dump(f.param_types).size());add(dump(f.returns).size());
        for(auto* ids:{&f.ports,&f.locals,&f.exits,&f.type_params})for(const auto& id:*ids)add(id.size());
        for(const auto& i:f.code){add(i.path.size());add(i.text.size());add(dump(i.literal).size());
            if(i.edges.size()>max_text/sizeof(uint32_t)||i.refs.size()>max_text/sizeof(int32_t))throw Error("E_RESOURCE","native continuation operand metadata exceeds limit",i.path);
            add(i.edges.size()*sizeof(uint32_t));add(i.refs.size()*sizeof(int32_t));
        }
    }
    for(const auto& i:p.imports){
        for(const auto* s:{&i.id,&i.package,&i.version,&i.operation,&i.abi})add(s->size());
        for(const auto& id:i.ports)add(id.size());
        add(dump(i.param_types).size());add(dump(i.returns).size());
    }
}

struct TempDir {
    fs::path path;
    explicit TempDir(const fs::path& parent) {
        auto tmpl=(parent/".bind-aot-XXXXXX").string();
        std::vector<char> bytes(tmpl.begin(),tmpl.end());bytes.push_back(0);
        char* p=::mkdtemp(bytes.data());if(!p)throw Error("E_BUILD","cannot create private compiler directory");
        path=p;
    }
    ~TempDir(){ std::error_code ec;fs::remove_all(path,ec); }
};
void execute(std::vector<std::string> const& args) {
    std::vector<char*> argv;for(const auto& a:args)argv.push_back(const_cast<char*>(a.c_str()));argv.push_back(nullptr);
    auto child=::fork();
    if(child<0)throw Error("E_BUILD","cannot start native C++ compiler");
    if(child==0) {::execvp(argv.front(),argv.data());_exit(127);}
    int status=0;pid_t waited;do {waited=::waitpid(child,&status,0);}while(waited<0 && errno==EINTR);
    if(waited<0 || !WIFEXITED(status) || WEXITSTATUS(status)!=0)
        throw Error("E_BUILD","native C++ compiler failed");
}
}

std::string emit_aot(const Program& p,uint32_t max_frames) {
    if(max_frames==0 || max_frames>AOT_DEFAULT_FRAMES)throw Error("E_DEPTH","native frame limit must be 1..256");
    if(p.functions.empty() || p.entry>=p.functions.size())throw Error("E_IR","invalid AOT entry ID");
    std::vector<StackLayout> layouts;for(const auto& f:p.functions)layouts.push_back(stack_layout(p,f));
    std::ostringstream out;
    out<<"// Derived Bind AOT C++; no bytecode dispatch loop.\n#include \"aot_support.hpp\"\n\n";
    for(size_t i=0;i<p.functions.size();++i)out<<"static bind::Value "<<symbol(i)<<"(bind::aot::State&,bind::aot::DenseArgs,bind::aot::Captures);\n";
    out<<"\n";
    out<<"static std::shared_ptr<const bind::Program> metadata() {\n  auto p=std::make_shared<bind::Program>();\n  p->entry="<<p.entry<<";\n";
    // Metadata contains only signatures and stable IDs, no bytecode bodies.
    // It supports closure type matching/capture routing at native ABI edges.
    for(const auto& f:p.functions){
        out<<"  { bind::Function f;\n    f.id="<<text(f.id)<<";\n    f.ports="<<string_list(f.ports)<<";\n    f.locals="<<string_list(f.locals)<<";\n"
           <<"    f.param_types=bind::parse("<<text(dump(Json(f.param_types)))<<").as_array();\n    f.returns=bind::parse("<<text(dump(f.returns))<<");\n"
           <<"    f.exits="<<string_list(f.exits)<<";\n    f.type_params="<<string_list(f.type_params)<<";\n"
           <<"    p->by_id.emplace(f.id,p->functions.size());p->functions.push_back(std::move(f));\n  }\n";
    }
    out<<"  return p;\n}\n\n";
    out<<"static std::vector<bind::Value> constants() {\n  std::vector<bind::Value> values;\n";
    std::vector<size_t> constant_bases;
    size_t constant_count=0;
    for(auto& f:p.functions){constant_bases.push_back(constant_count);for(auto& i:f.code)if(i.op==Op::Const){
        out<<"  values.push_back("<<value_literal(i.literal)<<");\n";++constant_count;
    }}
    out<<"  return values;\n}\n\n";
    for(size_t i=0;i<p.functions.size();++i)emit_function(out,p,i,layouts[i],constant_bases[i]);
    out<<"int main(int argc,char** argv) {\n  return bind::aot::entry(argc,argv,metadata,constants,{";
    for(size_t id=0;id<p.functions.size();++id){if(id)out<<",";out<<symbol(id);}
    out<<"}, "<<max_frames<<");\n}\n";
    return out.str();
}

std::string trusted_c_provider_sha256(){
#ifdef BIND_TRUSTED_C_PROVIDER_SHA256
    return BIND_TRUSTED_C_PROVIDER_SHA256;
#else
    return {};
#endif
}

std::string trusted_event_provider_sha256(){
#ifdef BIND_TRUSTED_EVENT_PROVIDER_SHA256
    return BIND_TRUSTED_EVENT_PROVIDER_SHA256;
#else
    return {};
#endif
}

std::string emit_async_aot(const Program& p,uint32_t max_frames) {
    if(max_frames==0 || max_frames>AOT_DEFAULT_FRAMES)throw Error("E_DEPTH","native frame limit must be 1..256");
    if(p.functions.empty()||p.entry>=p.functions.size())throw Error("E_IR","invalid native continuation entry");
    check_async_size(p);
    std::vector<StackLayout> layouts;for(const auto& f:p.functions)layouts.push_back(stack_layout(p,f,true));
    std::ostringstream out;
    out<<"// Derived Bind native continuations; no instruction decoder.\n#include \"aot_async_support.hpp\"\n\n";
    for(size_t i=0;i<p.functions.size();++i)out<<"static void "<<async_symbol(i)<<"(bind::NativeFrame&);\n";
    out<<"static std::shared_ptr<const bind::Program> metadata(){\n  auto p=std::make_shared<bind::Program>();\n  p->entry="<<p.entry<<";\n";
    for(const auto& f:p.functions){
        out<<"  {bind::Function f;\n    f.id="<<text(f.id)<<";f.ports="<<string_list(f.ports)<<";f.locals="<<string_list(f.locals)<<";\n"
           <<"    f.param_types=bind::parse("<<text(dump(Json(f.param_types)))<<").as_array();\n    f.returns=bind::parse("<<text(dump(f.returns))<<");\n"
           <<"    f.exits="<<string_list(f.exits)<<";f.type_params="<<string_list(f.type_params)<<";\n"
           <<"    f.effect_mask="<<f.effect_mask<<";f.requires_atomic="<<(f.requires_atomic?"true":"false")<<";\n"
           <<"    p->by_id.emplace(f.id,p->functions.size());p->functions.push_back(std::move(f));}\n";
    }
    for(const auto& i:p.imports){
        out<<"  {bind::Import i;\n    i.id="<<text(i.id)<<";i.package="<<text(i.package)<<";i.version="<<text(i.version)<<";\n"
           <<"    i.operation="<<text(i.operation)<<";i.abi="<<text(i.abi)<<";i.ports="<<string_list(i.ports)<<";\n"
           <<"    i.param_types=bind::parse("<<text(dump(Json(i.param_types)))<<").as_array();i.returns=bind::parse("<<text(dump(i.returns))<<");\n"
           <<"    p->by_import.emplace(i.id,p->imports.size());p->imports.push_back(std::move(i));}\n";
    }
    out<<"  return p;\n}\n\n";
    out<<"static const std::vector<bind::Value>& constant_pool(){\n  static const auto values=[](){std::vector<bind::Value> values;\n";
    size_t count=0;std::vector<size_t> bases;
    for(const auto& f:p.functions){bases.push_back(count);for(const auto& i:f.code)if(i.op==Op::Const){
        out<<"    values.push_back("<<value_literal(i.literal)<<");\n";++count;
    }}
    out<<"    return values;}();return values;\n}\n\n";
    for(size_t i=0;i<p.functions.size();++i)emit_async_function(out,p,i,layouts[i],bases[i]);
    out<<"int main(int argc,char** argv){\n  return bind::async_aot::entry(argc,argv,metadata,constant_pool,{";
    for(size_t i=0;i<p.functions.size();++i){if(i)out<<",";out<<async_symbol(i);}
    out<<"},"<<max_frames<<");\n}\n";
    auto rendered=out.str();if(rendered.size()>128*1024*1024)throw Error("E_RESOURCE","generated native continuation C++ exceeds 128 MiB");
    return rendered;
}

namespace {
void compile_source(std::string code,const std::string& output,const std::string& include_dir,const std::string& source_dir,
                    const std::string& compiler,bool scheduled) {
    try {
        auto dest=fs::absolute(output);
        if(fs::exists(dest) || fs::is_symlink(dest))throw Error("E_OUTPUT","native output already exists");
        TempDir tmp(dest.parent_path());
        auto source=tmp.path/"program.cpp", binary=tmp.path/"program";
        {std::ofstream file(source,std::ios::binary);file<<code;if(!file)throw Error("E_BUILD","cannot write derived C++ source");}
        std::vector<std::string> args{compiler,"-std=c++20","-O2","-ffunction-sections","-fdata-sections","-Wl,--gc-sections","-pthread",
            "-I",fs::absolute(include_dir).string(),source.string()};
        // Sync artifact links transport, value operations and heap only;
        // scheduled also links the activation kernel with interpreter dispatch
        // compiled out, plus common scheduler and permissioned host adapter.
        for(const auto* file:{"json.cpp","heap.cpp","value_ops.cpp"})
            args.push_back((fs::absolute(source_dir)/file).string());
        if(scheduled){
            args.push_back("-DBIND_NATIVE_ONLY");
            for(const auto* file:{"vm.cpp","scheduler.cpp","ffi.cpp","event_bridge.cpp"})args.push_back((fs::absolute(source_dir)/file).string());
            // Reuse both exact precompiled trusted C provider objects already
            // linked into the compiler. Copy the verified bytes into the
            // private linker directory so there is no TOCTOU between the
            // SHA check and actual link; do not regenerate C machine code.
            auto stage=[&](const std::string& name,const std::string& expected,const std::string& macro){
                if(expected.size()!=64)throw Error("E_BUILD","compiler lacks trusted "+name+" build identity");
                auto original=fs::absolute(source_dir).parent_path()/"build"/name;
                if(!fs::is_regular_file(original))throw Error("E_BUILD","missing trusted build/"+name+"; clean build Bind first");
                std::ifstream object(original,std::ios::binary);std::string bytes;char buf[65536];
                if(!object)throw Error("E_BUILD","cannot read trusted provider object "+name);
                while(object){object.read(buf,sizeof buf);auto n=size_t(object.gcount());
                    if(n>16*1024*1024-bytes.size())throw Error("E_BUILD","trusted provider object exceeds size bound");
                    bytes.append(buf,n);
                }
                if(object.bad()||sha256_bytes(bytes)!=expected)throw Error("E_BUILD","trusted provider object "+name+" does not match compiler-linked SHA-256");
                auto provider=tmp.path/name;
                {std::ofstream copy(provider,std::ios::binary);copy.write(bytes.data(),bytes.size());if(!copy)throw Error("E_BUILD","cannot stage verified provider object "+name);}
                args.push_back("-D"+macro+"=\""+expected+"\"");
                args.push_back(provider.string());
            };
            stage("c_provider.o",trusted_c_provider_sha256(),"BIND_C_PROVIDER_SHA256");
            stage("event_provider.o",trusted_event_provider_sha256(),"BIND_EVENT_PROVIDER_SHA256");
        }
        args.insert(args.end(),{"-o",binary.string()});execute(args);
        if(!fs::is_regular_file(binary))throw Error("E_BUILD","compiler did not emit native artifact");
        std::ifstream elf(binary,std::ios::binary);unsigned char header[64]{};
        elf.read(reinterpret_cast<char*>(header),sizeof(header));
        if(elf.gcount()<52 || header[0]!=0x7f || header[1]!='E'||header[2]!='L'||header[3]!='F' ||
           header[4]!=(sizeof(void*)==8?2:1) || (header[5]!=1&&header[5]!=2) || ::access(binary.c_str(),X_OK)!=0)
            throw Error("E_BUILD","compiler output is not a local ELF executable");
        const auto u16=[&](size_t at){return header[5]==1?uint16_t(header[at]|uint16_t(header[at+1])<<8):
                                                      uint16_t(uint16_t(header[at])<<8|header[at+1]);};
        const auto machine=u16(18),kind=u16(16);
#if defined(__x86_64__)
        constexpr uint16_t host_machine=62;
#elif defined(__aarch64__)
        constexpr uint16_t host_machine=183;
#elif defined(__i386__)
        constexpr uint16_t host_machine=3;
#else
        constexpr uint16_t host_machine=0;
#endif
        const uint16_t one=1;
        const auto host_endian=*reinterpret_cast<const unsigned char*>(&one)==1?1:2;
        bool has_entry=false;for(size_t j=24;j<24+sizeof(void*);++j)has_entry|=header[j]!=0;
        if(machine!=host_machine || (kind!=2&&kind!=3) || header[5]!=host_endian || !has_entry)
            throw Error("E_BUILD","ELF output target is not the current host ABI");
        std::error_code ec;fs::create_hard_link(binary,dest,ec);
        if(ec)throw Error(ec==std::errc::file_exists?"E_OUTPUT":"E_BUILD", "cannot install fresh native artifact: "+ec.message());
    }catch(const fs::filesystem_error& e){throw Error("E_BUILD",e.what());}
}
} // namespace
void build_aot(const Program& p,const std::string& output,const std::string& include_dir,const std::string& source_dir,
               const std::string& compiler,uint32_t max_frames){
    compile_source(emit_aot(p,max_frames),output,include_dir,source_dir,compiler,false);
}
void build_async_aot(const Program& p,const std::string& output,const std::string& include_dir,const std::string& source_dir,
                     const std::string& compiler,uint32_t max_frames){
    compile_source(emit_async_aot(p,max_frames),output,include_dir,source_dir,compiler,true);
}
} // namespace bind
