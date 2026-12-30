#pragma once
#include "ir.hpp"
#include "value.hpp"
#include "heap.hpp"
#include <cstdint>
#include <limits>
#include <map>
#include <optional>
#include <span>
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
// Shared width-aware exact integer semantics used both by legacy I64
// primitives and newly typed operations. Existing old primitive admission
// still checks the exact I64 carrier (Any is not an implicit cast).
Value integer_binary(std::string_view op,const Value& left,const Value& right,bool wrap=false);
Value integer_compare(std::string_view op,const Value& left,const Value& right);
Value integer_bit_binary(std::string_view op,const Value& left,const Value& right);
Value integer_bit_not(const Value&);
Value integer_shift(std::string_view op,const Value& value,const Value& count);
Value integer_cast(const Value& value,const Json& target_type,bool wrap);
Value fixed_int_literal(const Json& literal);
Json inspect_integer(const Value& value);
Value apply_integer_instruction(const Instruction&,const std::vector<Value>&);
Value fixed_float_literal(const Json&);
Json inspect_float(const Value&);
Value apply_float_instruction(const Instruction&,const std::vector<Value>&);
inline Value checked_binary(Prim op,const Value& left,const Value& right) {
    (void)checked_integer(left); (void)checked_integer(right);
    switch(op) {
    case Prim::Add:return integer_binary("add",left,right);
    case Prim::Sub:return integer_binary("sub",left,right);
    case Prim::Mul:return integer_binary("mul",left,right);
    case Prim::Div:return integer_binary("div",left,right);
    case Prim::Mod:return integer_binary("mod",left,right);
    case Prim::Lt:return integer_compare("lt",left,right);
    case Prim::Le:return integer_compare("le",left,right);
    case Prim::Gt:return integer_compare("gt",left,right);
    case Prim::Ge:return integer_compare("ge",left,right);
    default:throw Error("E_RUNTIME","not an i64 binary primitive");
    }
}

inline constexpr size_t MAX_VALUE_NODES=2'000'000;
inline constexpr size_t MAX_VALUE_BYTES=64*1024*1024;
inline constexpr size_t MAX_VALUE_DEPTH=192;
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
using TypeBindings=std::map<std::string,TypeSpec,std::less<>>;
TypeSpec decode_type(const Json&,const std::vector<std::string>& variables={});
TypeSpec infer_type(const Value&,const Heap* heap=nullptr);
bool matches_type(const Value&,const TypeSpec&,TypeBindings&,const Heap&);
// Generic activation admission: collect every argument constraint, solve,
// then validate with the fixed solution. Unknown evidence is not Any.
TypeBindings solve_type_bindings(
    std::span<const std::pair<const Value*,const TypeSpec*>> actual_formal,
    const Heap&, TypeBindings seeded={});
std::optional<TypeSpec> resolve_type_witness(const TypeSpec&,const TypeBindings&);
bool matches_bound_type(const Value&,const TypeSpec&,const TypeBindings&,const Heap&);
// Resolve complete sum type from the activation's generic bindings. No
// case-based narrowing or unbound type variable becomes a runtime witness.
TypeSpec resolve_sum_type(const TypeSpec&,const TypeBindings&);
Value make_sum_value(const TypeSpec&,std::string,Value,const Heap&);
// Construct typed collections from checked, fully resolved expected types.
// An ordinary Record is not implicitly converted into a Map by attachment.
Value make_map_value(const TypeSpec&,Value::Record,const Heap&);
Value make_list_value(const TypeSpec&,Value::List,const Heap&);
Value attach_type_witness(const Value&,const TypeSpec&,const Heap&);
Value wrap_exit(const Function&,int32_t reason,Value value);
} // namespace bind
