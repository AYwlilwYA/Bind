#pragma once
#include <cstdint>
#include "integer_width.hpp"
#include <bit>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>
#include <vector>

namespace bind {

struct Ref {
    std::uint64_t heap = 0;
    std::uint64_t id = 0;
    friend bool operator==(const Ref&, const Ref&) = default;
};
// The original I64 carrier is the canonical specialized Int64S value.
// Ref, Bool and all old variant ordinals stay unchanged. Narrow fixed-width
// values have explicit bit pattern, width and sign; no implicit conversion.
struct FixedInt {
    uint64_t bits=0;
    uint8_t width=0;
    bool is_signed=false;
    bool operator==(const FixedInt&) const = default;
};
enum class ValueKind { Unit, I64, Bool, Text, List, Record, Ref, FixedInt, Sum, Map };

// TypeSpec belongs to the same value model; Sum storage owns a complete
// immutable type witness, not a mutable JSON tag or only the active payload.
struct TypeSpec {
    enum class Kind { Any, Unit, I64, Bool, Text, List, Record, Cell, Closure,
                      Context, Group, Task, Variable, OpaqueRef, Quantified, FixedInt, Sum, Map };
    Kind kind=Kind::Any;
    std::string name;
    std::vector<TypeSpec> items;
    std::vector<std::string> keys;
    std::vector<std::string> quantified;
    uint8_t int_bits=0;
    bool int_signed=false;
    bool operator==(const TypeSpec&) const = default;
};


namespace detail {
struct Container {
    Container* next_delete = nullptr;
    virtual ~Container() = default;
};
struct ListStorage;
struct RecordStorage;
struct SumStorage;

// Intrusive deletion queue: each final-reference deleter schedules its node.
// Nested container children can enqueue their last releases while one parent
// is being destroyed. No recursive destructor chain or allocation in deleter.
inline void release_container(Container* object) noexcept {
    static thread_local Container* pending = nullptr;
    static thread_local bool draining = false;
    object->next_delete = pending;
    pending = object;
    if (draining) return;
    draining = true;
    while (pending != nullptr) {
        auto* current = pending;
        pending = current->next_delete;
        delete current;
    }
    draining = false;
}
}

class Value {
public:
    using List = std::vector<Value>;
    using Record = std::map<std::string, Value>;
    Value() noexcept = default;
    Value(const Value&) = default;
    Value& operator=(const Value&) = default;
    // The variant's default move would leave a Text/List/Record alternative
    // containing an empty shared_ptr. A moved-from value is defined as unit
    // instead, so an accidental getter cannot dereference that empty pointer.
    Value(Value&& other) noexcept : data_(std::move(other.data_)) {
        other.data_ = std::monostate{};
    }
    Value& operator=(Value&& other) noexcept {
        if (this != &other) {
            data_ = std::move(other.data_);
            other.data_ = std::monostate{};
        }
        return *this;
    }
    static Value unit() noexcept { return {}; }
    static Value i64(std::int64_t v) { return Value(v); }
    static Value fixed_int(uint64_t bits,uint8_t width,bool is_signed) {
        if(!integer_carrier_bits_valid(bits,width))
            throw std::runtime_error("E_TYPE: invalid/unsupported fixed integer carrier");
        if(width==64&&is_signed)return i64(std::bit_cast<int64_t>(bits));
        return Value(FixedInt{bits,width,is_signed});
    }
    static Value boolean(bool v) { return Value(v); }
    static Value text(std::string v) { return Value(std::make_shared<const std::string>(std::move(v))); }
    static Value list(List values,std::shared_ptr<const TypeSpec> witness={});
    static Value map(Record values,std::shared_ptr<const TypeSpec> witness);
    const TypeSpec* list_type_witness() const;
    const std::shared_ptr<const TypeSpec>& list_type_handle() const;
    const std::shared_ptr<const TypeSpec>& map_type_handle() const;
    const TypeSpec& map_type() const;
    const Record& as_map() const;
    static Value record(Record values);
    static Value sum(std::shared_ptr<const TypeSpec> type,std::string case_id,Value payload);
    const TypeSpec& sum_type() const;
    const std::string& sum_case() const;
    const Value& sum_payload() const;
    static Value ref(Ref r) { return Value(r); }

    ValueKind kind() const noexcept { return static_cast<ValueKind>(data_.index()); }
    std::int64_t as_i64() const { return get<std::int64_t>("i64"); }
    FixedInt as_fixed_int() const {
        if(kind()==ValueKind::I64)return {std::bit_cast<uint64_t>(as_i64()),64,true};
        return get<FixedInt>("fixed integer");
    }
    bool as_bool() const { return get<bool>("bool"); }
    const std::string& as_text() const { return *get<TextPtr>("text"); }
    const List& as_list() const;
    const Record& as_record() const;
    Ref as_ref() const { return get<Ref>("Ref"); }
    const void* container_identity() const noexcept;
    friend bool operator==(const Value&, const Value&);

private:
    using TextPtr = std::shared_ptr<const std::string>;
    using ListPtr = std::shared_ptr<const detail::ListStorage>;
    using RecordPtr = std::shared_ptr<const detail::RecordStorage>;
    // A separate semantic kind, reusing exactly the same immutable keyed
    // storage. The one-pointer wrapper avoids an ambiguous variant type.
    struct MapPtr { RecordPtr ptr; };
    using SumPtr = std::shared_ptr<const detail::SumStorage>;
    using Storage = std::variant<std::monostate, std::int64_t, bool, TextPtr, ListPtr, RecordPtr, Ref, FixedInt, SumPtr, MapPtr>;
    Storage data_;
    template<class T> explicit Value(T x) : data_(std::move(x)) {}
    template<class T> const T& get(const char* expected) const {
        if (auto p = std::get_if<T>(&data_)) return *p;
        throw std::runtime_error(std::string("E_TYPE: expected ") + expected);
    }
};

namespace detail {
struct ListStorage final : Container {
    Value::List values;
    std::shared_ptr<const TypeSpec> witness;
    explicit ListStorage(Value::List v,std::shared_ptr<const TypeSpec> t={})
        : values(std::move(v)),witness(std::move(t)) {}
};
struct RecordStorage final : Container {
    Value::Record values;
    std::shared_ptr<const TypeSpec> map_witness;
    explicit RecordStorage(Value::Record v,std::shared_ptr<const TypeSpec> t={})
        : values(std::move(v)),map_witness(std::move(t)) {}
};
struct SumStorage final : Container {
    std::shared_ptr<const TypeSpec> type;
    std::string case_id;
    Value payload;
    SumStorage(std::shared_ptr<const TypeSpec> t,std::string c,Value v)
        :type(std::move(t)),case_id(std::move(c)),payload(std::move(v)){}
};
}

inline Value Value::list(List values,std::shared_ptr<const TypeSpec> witness) {
    if(witness&&witness->kind!=TypeSpec::Kind::List)
        throw std::runtime_error("E_TYPE: expected complete list witness");
    return Value(ListPtr(new detail::ListStorage(std::move(values),std::move(witness)),
                         [](detail::ListStorage* p) noexcept { detail::release_container(p); }));
}
inline Value Value::record(Record values) {
    return Value(RecordPtr(new detail::RecordStorage(std::move(values)),
                        [](detail::RecordStorage* p) noexcept { detail::release_container(p); }));
}
inline Value Value::map(Record values,std::shared_ptr<const TypeSpec> witness) {
    if(!witness||witness->kind!=TypeSpec::Kind::Map)
        throw std::runtime_error("E_TYPE: expected complete homogeneous map witness");
    return Value(MapPtr{RecordPtr(new detail::RecordStorage(std::move(values),std::move(witness)),
                          [](detail::RecordStorage* p) noexcept { detail::release_container(p); })});
}
inline const TypeSpec* Value::list_type_witness() const { return get<ListPtr>("list")->witness.get(); }
inline const std::shared_ptr<const TypeSpec>& Value::list_type_handle() const { return get<ListPtr>("list")->witness; }
inline const std::shared_ptr<const TypeSpec>& Value::map_type_handle() const { return get<MapPtr>("map").ptr->map_witness; }
inline const TypeSpec& Value::map_type() const { return *get<MapPtr>("map").ptr->map_witness; }
inline const Value::Record& Value::as_map() const { return get<MapPtr>("map").ptr->values; }
inline Value Value::sum(std::shared_ptr<const TypeSpec> type,std::string case_id,Value payload) {
    if(!type||type->kind!=TypeSpec::Kind::Sum)
        throw std::runtime_error("E_TYPE: expected complete finite sum witness");
    return Value(SumPtr(new detail::SumStorage(std::move(type),std::move(case_id),std::move(payload)),
                       [](detail::SumStorage* p) noexcept { detail::release_container(p); }));
}
inline const TypeSpec& Value::sum_type() const { return *get<SumPtr>("sum")->type; }
inline const std::string& Value::sum_case() const { return get<SumPtr>("sum")->case_id; }
inline const Value& Value::sum_payload() const { return get<SumPtr>("sum")->payload; }
inline const Value::List& Value::as_list() const { return get<ListPtr>("list")->values; }
inline const Value::Record& Value::as_record() const { return get<RecordPtr>("record")->values; }
inline const void* Value::container_identity() const noexcept {
    if (auto p = std::get_if<ListPtr>(&data_)) return p->get();
    if (auto p = std::get_if<RecordPtr>(&data_)) return p->get();
    if (auto p = std::get_if<SumPtr>(&data_)) return p->get();
    if (auto p = std::get_if<MapPtr>(&data_)) return p->ptr.get();
    return nullptr;
}

// Structural value equality, never recursively descend through Ref edges.
// Explicit worklist permits deeply nested immutable containers without
// consuming the host stack; shared identical containers are an O(1) fast path.
inline bool operator==(const Value& a,const Value& b) {
    std::vector<std::pair<const Value*,const Value*>> pending{{&a,&b}};
    while (!pending.empty()) {
        auto [left,right] = pending.back();
        pending.pop_back();
        if (left == right) continue;
        if (left->kind() != right->kind()) return false;
        switch (left->kind()) {
        case ValueKind::Unit: break;
        case ValueKind::I64: if (left->as_i64()!=right->as_i64()) return false; break;
        case ValueKind::FixedInt: if (left->as_fixed_int()!=right->as_fixed_int()) return false; break;
        case ValueKind::Bool: if (left->as_bool()!=right->as_bool()) return false; break;
        case ValueKind::Text: if (left->as_text()!=right->as_text()) return false; break;
        case ValueKind::Ref: if (!(left->as_ref()==right->as_ref())) return false; break;
        case ValueKind::Sum: {
            if (left->container_identity()==right->container_identity()) break;
            if(left->sum_case()!=right->sum_case()||left->sum_type()!=right->sum_type())return false;
            pending.emplace_back(&left->sum_payload(),&right->sum_payload());break;
        }
        case ValueKind::List: {
            if (left->container_identity()==right->container_identity()) break;
            const auto& x=left->as_list(); const auto& y=right->as_list();
            if (x.size()!=y.size()) return false;
            for (std::size_t i=0;i<x.size();++i) pending.emplace_back(&x[i],&y[i]);
            break;
        }
        case ValueKind::Map:
        case ValueKind::Record: {
            if (left->container_identity()==right->container_identity()) break;
            const bool map=left->kind()==ValueKind::Map;
            if(map&&left->map_type()!=right->map_type())return false;
            const auto& x=map?left->as_map():left->as_record();
            const auto& y=map?right->as_map():right->as_record();
            if (x.size()!=y.size()) return false;
            auto j=y.begin();
            for (auto i=x.begin();i!=x.end();++i,++j) {
                if (i->first!=j->first) return false;
                pending.emplace_back(&i->second,&j->second);
            }
            break;
        }
        }
    }
    return true;
}

} // namespace bind
