// Independent narrow executor for BIND-MINI-1 compiler output.
// Deliberately does NOT call lower(), VM::call(), or inspect source AST.
// Primitive semantics and JSON transport are shared with the native runtime.
#include "ir.hpp"
#include "value_ops.hpp"
#include <array>
#include <charconv>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <set>
#include <sstream>
#include <string>
#include <vector>

namespace {
using bind::Json;
using bind::Value;
using bind::Prim;
using bind::Error;
using bind::Trap;
using Obj=Json::Object;
enum Code : int {Push=0,Load=1,Store=2,Primitive=3,Pack=4,Jz=5,Jmp=6,Label=7,Ret=8,Unbind=9};
constexpr std::array primitives{
    Prim::Add,Prim::Sub,Prim::Mul,Prim::Div,Prim::Mod,Prim::Eq,Prim::Ne,Prim::Lt,Prim::Le,
    Prim::Gt,Prim::Ge,Prim::And,Prim::Or,Prim::Not,Prim::Len,Prim::Get,Prim::Append,
    Prim::Remove,Prim::Concat,Prim::IsList,Prim::IsRecord,Prim::Select};
constexpr std::array<int,22> arities{2,2,2,2,2,2,2,2,2,2,2,2,2,1,1,2,2,2,2,1,1,3};
struct Instruction {
    Code op=Push;
    std::size_t a=0,b=0;
    Value literal;
};

void need(bool ok,const std::string& message) {
    if(!ok)throw Error("E_MINI",message);
}
std::size_t index(const Json& v,std::size_t exclusive,const char* label) {
    need(v.is_int()&&v.as_int()>=0&&static_cast<uint64_t>(v.as_int())<exclusive,
         std::string("invalid ")+label);
    return static_cast<std::size_t>(v.as_int());
}
std::string read(const char* path) {
    constexpr std::size_t MAX_MINI_INPUT_BYTES=64*1024*1024;
    std::ifstream f(path,std::ios::binary);
    need(bool(f),"cannot open file: "+std::string(path));
    std::string out;char chunk[65536];
    while(f){f.read(chunk,sizeof(chunk));auto n=static_cast<std::size_t>(f.gcount());
        need(n<=MAX_MINI_INPUT_BYTES-out.size(),"mini input exceeds 64 MiB");out.append(chunk,n);}
    need(!f.bad(),"input read failed");
    return out;
}
struct Program {
    std::size_t slots=0;
    std::vector<Instruction> code;
};
Program decode(const Json& raw) {
    need(raw.is_array()&&raw.as_array().size()==3,"invalid mini bytecode envelope");
    const auto& top=raw.as_array();
    need(top[0].is_text()&&top[0].as_text()=="BIND-MINI-1","unknown mini ISA");
    need(top[1].is_array()&&top[2].is_array(),"invalid slot/code table");
    const auto& names=top[1].as_array();
    need(!names.empty()&&names.size()<=100'000,"invalid slot count");
    std::set<std::string> distinct;
    for(const auto& name:names) {
        need(name.is_text()&&!name.as_text().empty()&&distinct.insert(name.as_text()).second,"invalid slot identity");
    }
    need(names[0].as_text()=="source","slot zero must be stable source port");
    Program program;program.slots=names.size();
    const auto& list=top[2].as_array();
    need(!list.empty()&&list.size()<=1'000'000,"invalid code size");
    std::map<std::size_t,std::size_t> labels;
    std::vector<std::pair<std::size_t,std::size_t>> jumps;
    for(const auto& raw_instr:list) {
        need(raw_instr.is_array()&&!raw_instr.as_array().empty(),"invalid bytecode instruction");
        const auto& fields=raw_instr.as_array();
        Instruction op;op.op=static_cast<Code>(index(fields[0],10,"opcode"));
        std::size_t required=(op.op==Ret?1:op.op==Primitive?3:2);
        need(fields.size()==required,"invalid instruction operands");
        switch(op.op){
            case Push:op.literal=bind::from_json(fields[1]);break;
            case Load:case Store:case Unbind:op.a=index(fields[1],program.slots,"slot");break;
            case Primitive:
                op.a=index(fields[1],primitives.size(),"primitive");
                op.b=index(fields[2],256,"arity");
                need(op.b==static_cast<std::size_t>(arities[op.a]),"primitive arity mismatch");break;
            case Pack:op.a=index(fields[1],1'000'001,"pack size");break;
            case Label: {
                auto label=index(fields[1],2'000'001,"label");
                need(labels.emplace(label,program.code.size()).second,"duplicate label");break;
            }
            case Jz:case Jmp: {
                auto label=index(fields[1],2'000'001,"jump label");
                jumps.emplace_back(program.code.size(),label);break;
            }
            case Ret:break;
        }
        program.code.push_back(std::move(op));
    }
    for(const auto& [pc,label]:jumps) {
        auto it=labels.find(label);need(it!=labels.end(),"missing jump label");
        program.code[pc].a=it->second;
    }
    return program;
}
std::vector<Value> pop_many(std::vector<Value>& stack,std::size_t n) {
    need(stack.size()>=n,"operand stack underflow");
    auto first=stack.end()-static_cast<std::ptrdiff_t>(n);
    std::vector<Value> args(std::make_move_iterator(first),std::make_move_iterator(stack.end()));
    stack.resize(stack.size()-n);
    return args;
}
Value execute(const Program& program,Value source,bind::ExecutionBudget& budget) {
    std::vector<std::optional<Value>> slots(program.slots);
    slots[0]=std::move(source);
    std::vector<Value> stack;
    bind::Heap heap; // shared primitive API; no heap primitives in the mini ISA
    std::size_t pc=0;
    while(pc<program.code.size()) {
        budget.tick("$mini/"+std::to_string(pc));
        const auto& i=program.code[pc++];
        switch(i.op) {
            case Push:stack.push_back(i.literal);break;
            case Load:need(slots[i.a].has_value(),"read unbound variable");stack.push_back(*slots[i.a]);break;
            case Store: {auto v=pop_many(stack,1);slots[i.a]=std::move(v[0]);break;}
            case Unbind:slots[i.a].reset();break;
            case Primitive: {
                auto args=pop_many(stack,i.b);
                auto value=bind::apply_primitive(primitives[i.a],args,heap);
                stack.push_back(std::move(value));break;
            }
            case Pack: {
                auto args=pop_many(stack,i.a);
                auto value=Value::list(std::move(args));bind::validate_value(value);
                stack.push_back(std::move(value));break;
            }
            case Jz: {auto v=pop_many(stack,1);if(!bind::truth(v[0]))pc=i.a;break;}
            case Jmp:pc=i.a;break;
            case Label:break;
            case Ret:
                need(stack.size()==1,"return must leave exactly one value");
                return stack.back();
        }
        need(stack.size()<=1'000'000,"operand stack limit");
    }
    throw Error("E_MINI","program fell through without return");
}
void output(Obj o){std::cout<<bind::dump(Json(std::move(o)))<<'\n';}
}
int main(int argc,char**argv) {
    if(argc!=3&&argc!=4) {
        std::cerr<<"usage: bind-mini-run BYTECODE.json ARGUMENTS.json [BUDGET]\n";return 2;
    }
    bind::ExecutionBudget budget(100'000'000);
    try {
        if(argc==4) {
            std::string text=argv[3];uint64_t n=0;
            auto [end,err]=std::from_chars(text.data(),text.data()+text.size(),n);
            need(err==std::errc{}&&end==text.data()+text.size()&&n>0&&n<=uint64_t(std::numeric_limits<int64_t>::max()),"invalid budget");
            budget.limit=n;
        }
        Program program=decode(bind::parse(read(argv[1])));
        Json args=bind::parse(read(argv[2]));
        need(args.is_object()&&args.as_object().size()==1&&args.contains("source"),"one stable source argument required");
        Value value=execute(program,bind::from_json(args.at("source")),budget);
        output({{"ok",true},{"mode","mini_bytecode"},{"steps",int64_t(budget.steps)},{"value",bind::to_json(value)}});
        return 0;
    } catch(const bind::Error& e) {
        output({{"ok",false},{"code",e.code},{"message",std::string(e.what())},{"path",e.path},{"steps",int64_t(budget.steps)}});
        return 1;
    } catch(const std::exception& e) {
        output({{"ok",false},{"code","E_MINI"},{"message",std::string(e.what())},{"steps",int64_t(budget.steps)}});
        return 1;
    }
}
