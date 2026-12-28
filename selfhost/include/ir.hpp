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
                Jump, JumpFalse, End, Dup, Pop, Emit, Wait, Spawn, Join, AtomicBegin, AtomicEnd, ForeignCall };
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
};
struct Import {
    std::string id, package, version, operation, abi;
    std::vector<std::string> ports;
    std::vector<Json> param_types;
    Json returns;
};
struct Program {
    std::vector<Function> functions;
    uint32_t entry=0;
    std::map<std::string,uint32_t,std::less<>> by_id;
    std::vector<Import> imports;
    std::map<std::string,uint32_t,std::less<>> by_import;
};
Program lower(const Json&);
Json link_bundle(const Json&);
Json describe(const Program&);
std::string_view op_name(Op);
std::string_view prim_name(Prim);
} // namespace bind
