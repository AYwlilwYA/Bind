#pragma once
#include <cstdint>
#include <map>
#include <stdexcept>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

namespace bind {
struct Error : std::runtime_error {
    std::string code, path;
    Error(std::string c, std::string m, std::string p="$")
        : std::runtime_error(std::move(m)), code(std::move(c)), path(std::move(p)) {}
};
struct Json {
    using Array = std::vector<Json>;
    using Object = std::map<std::string,Json,std::less<>>;
    std::variant<std::nullptr_t,bool,int64_t,std::string,Array,Object> value;
    Json():value(nullptr) {}
    Json(std::nullptr_t):value(nullptr) {}
    Json(bool x):value(x) {}
    Json(int x):value(int64_t(x)) {}
    Json(int64_t x):value(x) {}
    Json(std::string x):value(std::move(x)) {}
    Json(const char* x):value(std::string(x)) {}
    Json(Array x):value(std::move(x)) {}
    Json(Object x):value(std::move(x)) {}
    bool is_null() const { return value.index()==0; }
    bool is_bool() const { return value.index()==1; }
    bool is_int() const { return value.index()==2; }
    bool is_text() const { return value.index()==3; }
    bool is_array() const { return value.index()==4; }
    bool is_object() const { return value.index()==5; }
    bool as_bool() const { return std::get<bool>(value); }
    int64_t as_int() const { return std::get<int64_t>(value); }
    const std::string& as_text() const { return std::get<std::string>(value); }
    const Array& as_array() const { return std::get<Array>(value); }
    Array& as_array() { return std::get<Array>(value); }
    const Object& as_object() const { return std::get<Object>(value); }
    Object& as_object() { return std::get<Object>(value); }
    bool contains(std::string_view k) const { return is_object() && as_object().contains(k); }
    const Json& at(std::string_view k) const { auto it=as_object().find(k); if(it==as_object().end()) throw std::out_of_range(std::string(k)); return it->second; }
    Json& at(std::string_view k) { auto it=as_object().find(k); if(it==as_object().end()) throw std::out_of_range(std::string(k)); return it->second; }
    bool operator==(const Json&) const = default;
};
Json parse(std::string_view);
std::string dump(const Json&);
enum class Op { Const, Load, Bind, Unbind, List, Record, Prim, Call, Closure, Invoke,
                Jump, JumpFalse, End, Dup, Pop, Emit, Wait, Spawn, Join, AtomicBegin, AtomicEnd, ForeignCall,
                ConstInt, IntBinary, BitBinary, BitUnary, Shift, IntCompare, CastInt, Variant, Match, ConstFloat, FloatBinary, FloatUnary, FloatCompare, CastNumeric };
enum class Prim { Add, Sub, Mul, Div, Mod, Eq, Ne, Lt, Le, Gt, Ge, And, Or, Not, Select,
                  Len, Get, Append, Remove, Concat, IsList, IsRecord, Alloc, Read, Write, ContextId, GroupNew, GroupClose, GroupCancel, Now, CellRead, CellWrite,
                  Keys, Has, Put, DropKey, IsI64, IsBool, IsText, IsUnit, IsRef, Slice,
                  I64Text, TextI64, TextBytes, BytesText, JsonText, TextJson, JoinText };
struct Instruction {
    Op op = Op::Const;
    int32_t a=0,b=0;
    std::vector<uint32_t> edges;
    std::string text,path;
    Json literal;
    std::vector<int32_t> refs;
    // Derived by source checker (and by verified typed-IR import); not a source field.
    Json checked_operand_type;
};
// Derived from checked local operations and conservative transitive calls.
// These flags are not user annotations or permission grants.
enum Effect : uint32_t {
    EffectHeap=1u<<0, EffectActivation=1u<<1, EffectClock=1u<<2,
    EffectStateRead=1u<<3, EffectStateWrite=1u<<4, EffectAtomic=1u<<5,
    EffectForeign=1u<<6, EffectDynamic=1u<<7, EffectContext=1u<<8
};
inline constexpr uint32_t EFFECT_MAY_PAUSE=EffectActivation|EffectClock|
    EffectStateRead|EffectStateWrite|EffectAtomic|EffectForeign|EffectDynamic;
struct Function {
    std::string id;
    std::vector<std::string> ports;
    std::vector<Json> param_types;
    Json returns;
    std::vector<std::string> exits;
    std::vector<std::string> locals; // parameters first, then dense local IDs
    std::vector<Instruction> code;
    std::vector<std::string> type_params;
    uint32_t effect_mask=0;
    bool requires_atomic=false;
    // Schema5 typed exits: returns is the derived complete Sum; End carries the selected payload.
    bool typed_exits=false;
};
struct Import {
    std::string id, package, version, operation, abi;
    std::vector<std::string> ports;
    std::vector<Json> param_types;
    Json returns;
};
// A checked stable binding of observations to an ordinary Bool definition.
// No copied predicate body, no host authorization; IDs are derived indices
// into this exact checked Program and translated to stable IDs for projection.
enum class ConstraintBoundary { Enter, Return, Commit };
enum class ConstraintObservation { Input, Result, BeforeCell, TentativeCell };
struct ConstraintBinding {
    uint32_t predicate_port=0;
    ConstraintObservation observation=ConstraintObservation::Input;
    uint32_t input_port=0;
    bool dynamic_type_check=false;
    std::string cell; // actual stable host-registry key for transaction observations
};
struct ConstraintRelation {
    std::string id;
    int64_t revision=0;
    uint32_t target=0,predicate=0;
    ConstraintBoundary boundary=ConstraintBoundary::Enter;
    std::vector<ConstraintBinding> bindings;
    std::vector<uint32_t> predicate_dependencies;
    std::vector<uint32_t> target_dependencies;
    uint32_t atomic_region=UINT32_MAX; // only Commit; derived index, never source authority
};
struct AtomicRegion {
    uint32_t owner=0,begin_pc=0,end_pc=0;
    std::string id; // stable within owner DefID; source optional except constrained site
    std::vector<std::string> reads,writes; // conservative literal-key scope
    bool footprint_complete=false; // required true by every commit relation, false otherwise if unknown
};
struct Program {
    std::vector<Function> functions;
    uint32_t entry=0;
    std::map<std::string,uint32_t,std::less<>> by_id;
    std::vector<Import> imports;
    std::map<std::string,uint32_t,std::less<>> by_import;
    uint32_t source_schema=1;
    bool extended_scalar=false;
    std::vector<ConstraintRelation> constraints;
    std::vector<AtomicRegion> atomic_regions;
    // Derived from admitted sum types/constructors/matches; legacy transport
    // and native admission must reject rather than drop them.
    bool extended_sum=false;
    bool extended_collections=false; // derived typed Map semantics, legacy/native gates explicit
    bool extended_float=false; // derived by checker/independent loader, never authority
};
Program lower(const Json&);
Json link_bundle(const Json&);
Json describe(const Program&);
std::string_view op_name(Op);
std::string_view prim_name(Prim);
} // namespace bind
