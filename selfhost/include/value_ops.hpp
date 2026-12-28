#pragma once
#include "ir.hpp"
#include "value.hpp"
#include "heap.hpp"
#include <cstdint>
#include <limits>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace bind {

// Shared operation semantics for bytecode and AOT. The AOT executable can link
// this unit without linking the VM dispatcher.
struct Trap : Error {
    uint64_t steps;
    Trap(std::string code, std::string message, std::string path="$",
         uint64_t steps=0) : Error(std::move(code),std::move(message),std::move(path)),
                            steps(steps) {}
};

struct ExecutionBudget {
    uint64_t limit=10'000'000, steps=0;
    explicit ExecutionBudget(uint64_t max_steps=10'000'000):limit(max_steps) {}
    void tick(std::string_view path) {
        if (steps >= limit) throw Trap("E_BUDGET","bytecode dispatch budget exhausted",
                                      std::string(path),steps);
        ++steps;
    }
};

inline int64_t checked_integer(const Value& value) {
    if(value.kind()!=ValueKind::I64)throw Error("E_TYPE","expected exact i64");
    return value.as_i64();
}
inline int64_t checked_narrow(__int128 result) {
    if(result<INT64_MIN||result>INT64_MAX)throw Error("E_OVERFLOW","signed i64 overflow");
    return int64_t(result);
}
inline Value checked_binary(Prim op,const Value& left,const Value& right) {
    const auto x=checked_integer(left), y=checked_integer(right);
    switch(op) {
    case Prim::Add:return Value::i64(checked_narrow(__int128(x)+y));
    case Prim::Sub:return Value::i64(checked_narrow(__int128(x)-y));
    case Prim::Mul:return Value::i64(checked_narrow(__int128(x)*y));
    case Prim::Div:case Prim::Mod:{
        if(y==0)throw Error("E_DIV_ZERO","division by zero");
        const __int128 q=__int128(x)/y;
        return Value::i64(checked_narrow(op==Prim::Div?q:__int128(x)-q*y));
    }
    case Prim::Lt:return Value::boolean(x<y);
    case Prim::Le:return Value::boolean(x<=y);
    case Prim::Gt:return Value::boolean(x>y);
    case Prim::Ge:return Value::boolean(x>=y);
    default:throw Error("E_RUNTIME","not an i64 binary primitive");
    }
}

inline constexpr size_t MAX_VALUE_NODES=2'000'000;
inline constexpr size_t MAX_VALUE_BYTES=64*1024*1024;
inline constexpr size_t MAX_VALUE_DEPTH=192;
struct ValueSize { size_t nodes=0,bytes=0,depth=0; };
ValueSize measure_value(const Value&);
void validate_value(const Value&);
void validate_boundary_value(const Value&,const Heap&);
Value from_json(const Json&);
Json to_json(const Value&); // transport: Ref rejected rather than forged/reimported
Json inspect_value(const Value&); // inspection only, symbolic reference identity
bool truth(const Value&);
Value apply_primitive(Prim,const std::vector<Value>&,Heap&,uint64_t context=1);

// Runtime parameter/return checks against precompiled type descriptors. Type
// bindings are per activation (generic erasure is not unchecked execution).
struct TypeSpec {
    enum class Kind { Any, Unit, I64, Bool, Text, List, Record, Cell, Closure,
                      Context, Group, Task, Variable, OpaqueRef, Quantified };
    Kind kind=Kind::Any;
    std::string name;
    std::vector<TypeSpec> items;
    std::vector<std::string> keys;
    std::vector<std::string> quantified;
    bool operator==(const TypeSpec&) const = default;
};
using TypeBindings=std::map<std::string,TypeSpec,std::less<>>;
TypeSpec decode_type(const Json&,const std::vector<std::string>& variables={});
TypeSpec infer_type(const Value&,const Heap* heap=nullptr);
bool matches_type(const Value&,const TypeSpec&,TypeBindings&,const Heap&);
Value wrap_exit(const Function&,int32_t reason,Value value);
} // namespace bind
