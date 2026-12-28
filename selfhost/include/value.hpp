#pragma once
#include <cstdint>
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
enum class ValueKind { Unit, I64, Bool, Text, List, Record, Ref };

namespace detail {
struct Container {
    Container* next_delete = nullptr;
    virtual ~Container() = default;
};
struct ListStorage;
struct RecordStorage;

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
    static Value boolean(bool v) { return Value(v); }
    static Value text(std::string v) { return Value(std::make_shared<const std::string>(std::move(v))); }
    static Value list(List values);
    static Value record(Record values);
    static Value ref(Ref r) { return Value(r); }

    ValueKind kind() const noexcept { return static_cast<ValueKind>(data_.index()); }
    std::int64_t as_i64() const { return get<std::int64_t>("i64"); }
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
    using Storage = std::variant<std::monostate, std::int64_t, bool, TextPtr, ListPtr, RecordPtr, Ref>;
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
    explicit ListStorage(Value::List v) : values(std::move(v)) {}
};
struct RecordStorage final : Container {
    Value::Record values;
    explicit RecordStorage(Value::Record v) : values(std::move(v)) {}
};
}

inline Value Value::list(List values) {
    return Value(ListPtr(new detail::ListStorage(std::move(values)),
                         [](detail::ListStorage* p) noexcept { detail::release_container(p); }));
}
inline Value Value::record(Record values) {
    return Value(RecordPtr(new detail::RecordStorage(std::move(values)),
                        [](detail::RecordStorage* p) noexcept { detail::release_container(p); }));
}
inline const Value::List& Value::as_list() const { return get<ListPtr>("list")->values; }
inline const Value::Record& Value::as_record() const { return get<RecordPtr>("record")->values; }
inline const void* Value::container_identity() const noexcept {
    if (auto p = std::get_if<ListPtr>(&data_)) return p->get();
    if (auto p = std::get_if<RecordPtr>(&data_)) return p->get();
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
        case ValueKind::Bool: if (left->as_bool()!=right->as_bool()) return false; break;
        case ValueKind::Text: if (left->as_text()!=right->as_text()) return false; break;
        case ValueKind::Ref: if (!(left->as_ref()==right->as_ref())) return false; break;
        case ValueKind::List: {
            if (left->container_identity()==right->container_identity()) break;
            const auto& x=left->as_list(); const auto& y=right->as_list();
            if (x.size()!=y.size()) return false;
            for (std::size_t i=0;i<x.size();++i) pending.emplace_back(&x[i],&y[i]);
            break;
        }
        case ValueKind::Record: {
            if (left->container_identity()==right->container_identity()) break;
            const auto& x=left->as_record(); const auto& y=right->as_record();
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
