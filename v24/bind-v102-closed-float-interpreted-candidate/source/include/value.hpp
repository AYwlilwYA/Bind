#pragma once
#include <cstdint>
#include <cstddef>
#include <algorithm>
#include <atomic>
#include <string_view>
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
// Exact Float representation distinct from FixedInt, preserve all existing
// ordinals and persistent List/Map/Record storage.
struct FixedFloat {
    uint64_t bits=0;
    uint8_t width=0;
    bool operator==(const FixedFloat&) const = default;
};
enum class ValueKind { Unit, I64, Bool, Text, List, Record, Ref, FixedInt, Sum, Map, Float };
// Exact logical occurrence count, unchanged resource semantics.
struct ValueSize { size_t nodes=0,bytes=0,depth=0; };

// TypeSpec belongs to the same value model; Sum storage owns a complete
// immutable type witness, not a mutable JSON tag or only the active payload.
struct TypeSpec {
    enum class Kind { Any, Unit, I64, Bool, Text, List, Record, Cell, Closure,
                      Context, Group, Task, Variable, OpaqueRef, Quantified, FixedInt, Sum, Map, Float };
    Kind kind=Kind::Any;
    std::string name;
    std::vector<TypeSpec> items;
    std::vector<std::string> keys;
    std::vector<std::string> quantified;
    uint8_t int_bits=0; // historical exact numeric leaf width, including Float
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
struct MapStorage;
class PersistentMap;
class PersistentList;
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
    static Value fixed_float(uint64_t bits,uint8_t width) {
        if((width!=32&&width!=64)||(width==32&&(bits>>32)!=0))
            throw std::runtime_error("E_TYPE: invalid exact float carrier");
        return Value(FixedFloat{bits,width});
    }
    FixedFloat as_fixed_float() const {return get<FixedFloat>("float");}
    static Value boolean(bool v) { return Value(v); }
    static Value text(std::string v) { return Value(std::make_shared<const std::string>(std::move(v))); }
    static Value list(List values,std::shared_ptr<const TypeSpec> witness={});
    static Value map(Record values,std::shared_ptr<const TypeSpec> witness);
    const TypeSpec* list_type_witness() const;
    const std::shared_ptr<const TypeSpec>& list_type_handle() const;
    const std::shared_ptr<const TypeSpec>& map_type_handle() const;
    const TypeSpec& map_type() const;
    const detail::PersistentMap& as_map() const;
    Value map_put(std::string key,Value value) const;
    Value map_drop(const std::string& key) const;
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
    const detail::PersistentList& as_list() const;
    Value list_put(size_t index,Value value) const;
    Value list_append(Value value) const;
    Value list_remove(size_t index) const;
    Value list_slice(size_t lo,size_t hi) const;
    Value list_with_witness(std::shared_ptr<const TypeSpec> witness) const;
    const detail::PersistentMap& as_record() const;
    Value record_put(std::string key,Value value) const;
    Value record_drop(const std::string& key) const;
    Ref as_ref() const { return get<Ref>("Ref"); }
    const void* container_identity() const noexcept;
    friend bool operator==(const Value&, const Value&);

private:
    using TextPtr = std::shared_ptr<const std::string>;
    using ListPtr = std::shared_ptr<const detail::ListStorage>;
    using RecordPtr = std::shared_ptr<const detail::RecordStorage>;
    // Map keeps its semantic variant ordinal but has a persistent tree
    // representation. Every C++ consumer is rebuilt in this version.
    struct MapPtr { std::shared_ptr<const detail::MapStorage> ptr; };
    using SumPtr = std::shared_ptr<const detail::SumStorage>;
    using Storage = std::variant<std::monostate, std::int64_t, bool, TextPtr, ListPtr, RecordPtr, Ref, FixedInt, SumPtr, MapPtr, FixedFloat>;
    Storage data_;
    static Value list_from_tree(detail::PersistentList values,std::shared_ptr<const TypeSpec> witness);
    static Value record_from_tree(detail::PersistentMap values);
    template<class T> explicit Value(T x) : data_(std::move(x)) {}
    template<class T> const T& get(const char* expected) const {
        if (auto p = std::get_if<T>(&data_)) return *p;
        throw std::runtime_error(std::string("E_TYPE: expected ") + expected);
    }
};

namespace detail {
// Ordered persistent chunk vector. Leaves carry at most 32 shallow Value
// slots; interior balancing uses sequence length, never element identity.
// Cached logical measure accounts for every occurrence, regardless of
// sharing. The only payload-size producers are trusted runtime methods.
class PersistentList {
    static constexpr size_t CHUNK=32;
    struct Slot {Value value;ValueSize measured;};
    struct Node;
    using Ptr=std::shared_ptr<const Node>;
    struct Node {
        std::vector<Slot> slots;
        Ptr left,right;
        size_t count=0,height=0;
        ValueSize total{};
        explicit Node(std::vector<Slot> v):slots(std::move(v)),count(slots.size()),height(1){
            for(const auto& x:slots){total.nodes+=x.measured.nodes;total.bytes+=x.measured.bytes;total.depth=std::max(total.depth,x.measured.depth+1);}
            ++allocated_nodes;allocated_slots+=slots.size();
        }
        Node(Ptr l,Ptr r):left(std::move(l)),right(std::move(r)),count(size(left)+size(right)),height(1+std::max(h(left),h(right))){
            auto a=summary(left),b=summary(right);total={a.nodes+b.nodes,a.bytes+b.bytes,std::max(a.depth,b.depth)};++allocated_nodes;
        }
        bool leaf()const noexcept{return !left;}
    };
    Ptr root;
    inline static std::atomic<uint64_t> allocated_nodes{0},allocated_slots{0};
    static size_t size(const Ptr& p){return p?p->count:0;}
    static size_t h(const Ptr& p){return p?p->height:0;}
    static ValueSize summary(const Ptr& p){return p?p->total:ValueSize{};}
    static Ptr leaf(std::vector<Slot> v){if(v.empty())return {};return std::make_shared<const Node>(std::move(v));}
    static Ptr branch(Ptr l,Ptr r){if(!l)return r;
        if(!r)return l;
        return std::make_shared<const Node>(std::move(l),std::move(r));}
    static Ptr balance(Ptr l,Ptr r){
        if(!l)return r;
        if(!r)return l;
        const auto hl=h(l),hr=h(r);
        if(hl>hr+1){
            if(h(l->right)>h(l->left)){auto m=l->right;return branch(branch(l->left,m->left),branch(m->right,r));}
            return branch(l->left,branch(l->right,r));
        }
        if(hr>hl+1){
            if(h(r->left)>h(r->right)){auto m=r->left;return branch(branch(l,m->left),branch(m->right,r->right));}
            return branch(branch(l,r->left),r->right);
        }
        return branch(std::move(l),std::move(r));
    }
    // Concatenate two balanced trees of possibly different heights,
    // copying only the taller boundary and rebalancing once per level.
    static Ptr join(Ptr l,Ptr r){
        if(!l)return r;
        if(!r)return l;
        if(h(l)>h(r)+1)return balance(l->left,join(l->right,r));
        if(h(r)>h(l)+1)return balance(join(l,r->left),r->right);
        return branch(std::move(l),std::move(r));
    }
    static Ptr set(const Ptr& p,size_t i,const Slot& v){
        if(p->leaf()){auto a=p->slots;a.at(i)=v;return leaf(std::move(a));}
        const auto left=size(p->left);
        return i<left?branch(set(p->left,i,v),p->right):branch(p->left,set(p->right,i-left,v));
    }
    static Ptr append(const Ptr& p,const Slot& v){
        if(!p)return leaf({v});
        if(p->leaf()){
            if(p->slots.size()<CHUNK){auto a=p->slots;a.push_back(v);return leaf(std::move(a));}
            return branch(p,leaf({v}));
        }
        return balance(p->left,append(p->right,v));
    }
    static Ptr remove(const Ptr& p,size_t i){
        if(p->leaf()){auto a=p->slots;a.erase(a.begin()+i);return leaf(std::move(a));}
        const auto left=size(p->left);
        return i<left?join(remove(p->left,i),p->right):join(p->left,remove(p->right,i-left));
    }
    static Ptr slice(const Ptr& p,size_t lo,size_t hi){
        if(lo==hi)return {};
        if(lo==0&&hi==size(p))return p;
        if(p->leaf())return leaf(std::vector<Slot>(p->slots.begin()+lo,p->slots.begin()+hi));
        const auto left=size(p->left);
        if(hi<=left)return slice(p->left,lo,hi);
        if(lo>=left)return slice(p->right,lo-left,hi-left);
        return join(slice(p->left,lo,left),slice(p->right,0,hi-left));
    }
    template<class Measure>static Ptr build(Value::List& values,size_t& i,size_t count,Measure& measure){
        if(!count)return {};
        if(count==1){
            std::vector<Slot> a;a.reserve(std::min(CHUNK,values.size()-i));
            for(size_t j=0;j<CHUNK&&i<values.size();++j,++i){
                auto m=measure(values[i]);a.push_back({std::move(values[i]),m});
            }
            return leaf(std::move(a));
        }
        auto l=build(values,i,count/2,measure);
        auto r=build(values,i,count-count/2,measure);
        return branch(std::move(l),std::move(r));
    }
    explicit PersistentList(Ptr p):root(std::move(p)){}
public:
    PersistentList()=default;
    template<class Measure>explicit PersistentList(Value::List values,Measure measure){
        size_t i=0;root=build(values,i,(values.size()+CHUNK-1)/CHUNK,measure);
    }
    size_t size()const noexcept{return size(root);}
    bool empty()const noexcept{return !root;}
    size_t height()const noexcept{return h(root);}
    ValueSize cached_elements_size()const noexcept{return summary(root);}
    static uint64_t allocated_tree_nodes()noexcept{return allocated_nodes.load();}
    static uint64_t allocated_element_slots()noexcept{return allocated_slots.load();}
    const Value& operator[](size_t i)const{
        if(i>=size())throw std::out_of_range("list index");
        auto p=root.get();
        while(!p->leaf()){const auto n=size(p->left);if(i<n)p=p->left.get();else{i-=n;p=p->right.get();}}
        return p->slots[i].value;
    }
    const Value& front()const{return (*this)[0];}
    PersistentList set(size_t i,const Value& v,ValueSize m)const{if(i>=size())throw std::out_of_range("list index");return PersistentList(set(root,i,{v,m}));}
    PersistentList append(const Value& v,ValueSize m)const{return PersistentList(append(root,{v,m}));}
    PersistentList remove(size_t i)const{if(i>=size())throw std::out_of_range("list index");return PersistentList(remove(root,i));}
    PersistentList slice(size_t lo,size_t hi)const{if(lo>hi||hi>size())throw std::out_of_range("list slice");return PersistentList(slice(root,lo,hi));}
    class const_iterator{
        std::vector<const Node*> pending;
        const Node* current=nullptr;
        size_t index=0;
        void descend(const Node* p){
            while(p&&!p->leaf()){pending.push_back(p->right.get());p=p->left.get();}
            current=p;index=0;
        }
    public:
        const_iterator()=default;
        explicit const_iterator(const Node* p){descend(p);}
        const Value& operator*()const{return current->slots[index].value;}
        const Value* operator->()const{return &current->slots[index].value;}
        const_iterator& operator++(){
            if(++index<current->slots.size())return *this;
            if(pending.empty()){current=nullptr;index=0;}
            else {auto p=pending.back();pending.pop_back();descend(p);}
            return *this;
        }
        bool operator==(const const_iterator& o)const{return current==o.current&&index==o.index;}
    };
    const_iterator begin()const{return const_iterator(root.get());}
    const_iterator end()const{return {};}
};
struct ListStorage final : Container {
    PersistentList values;
    std::shared_ptr<const TypeSpec> witness;
    explicit ListStorage(PersistentList v,std::shared_ptr<const TypeSpec> t={})
        : values(std::move(v)),witness(std::move(t)) {}
};
// Persistent AVL: immutable nodes share untouched subtrees. The cached
// size measures logical occurrences (not physical distinct nodes). The
// only constructor inputs for payload sizes come from measure_value in
// value_ops.cpp; never from user data or a wire certificate.
class PersistentMap {
    struct Node;
    using Ptr=std::shared_ptr<const Node>;
    struct Node {
        std::pair<const std::string,Value> entry;
        ValueSize payload,total;
        Ptr left,right;
        size_t count,height;
        Node(std::string k,Value v,ValueSize m,Ptr l,Ptr r)
         :entry(std::move(k),std::move(v)),payload(m),left(std::move(l)),right(std::move(r)),
          count(1+size(left)+size(right)),height(1+std::max(h(left),h(right))){
            const auto a=summary(left),b=summary(right);
            total={a.nodes+b.nodes+payload.nodes,a.bytes+b.bytes+entry.first.size()+8+payload.bytes,
                   std::max({a.depth,b.depth,payload.depth+1})};
            ++allocations;
        }
    };
    Ptr root;
    // Count actual successfully constructed physical tree slots. Diagnostic
    // only: no user-visible state, no change to VM budgets.
    inline static std::atomic<uint64_t> allocations{0};
    static size_t size(const Ptr& p){return p?p->count:0;}
    static size_t h(const Ptr& p){return p?p->height:0;}
    static ValueSize summary(const Ptr& p){return p?p->total:ValueSize{};}
    static Ptr node(std::string k,Value v,ValueSize m,Ptr l={},Ptr r={}){
        return std::make_shared<const Node>(std::move(k),std::move(v),m,std::move(l),std::move(r));
    }
    static Ptr clone(const Ptr& p,Ptr l,Ptr r){return node(p->entry.first,p->entry.second,p->payload,std::move(l),std::move(r));}
    static Ptr rotate_left(const Ptr& p){auto q=p->right;return clone(q,clone(p,p->left,q->left),q->right);}
    static Ptr rotate_right(const Ptr& p){auto q=p->left;return clone(q,q->left,clone(p,q->right,p->right));}
    static Ptr balance(Ptr p){
        auto hl=h(p->left),hr=h(p->right);
        if(hl>hr+1){if(h(p->left->right)>h(p->left->left))p=clone(p,rotate_left(p->left),p->right);return rotate_right(p);}
        if(hr>hl+1){if(h(p->right->left)>h(p->right->right))p=clone(p,p->left,rotate_right(p->right));return rotate_left(p);}
        return p;
    }
    static Ptr insert(const Ptr& p,const std::string& k,const Value& v,ValueSize m){
        if(!p)return node(k,v,m);
        if(k<p->entry.first)return balance(clone(p,insert(p->left,k,v,m),p->right));
        if(p->entry.first<k)return balance(clone(p,p->left,insert(p->right,k,v,m)));
        return node(k,v,m,p->left,p->right);
    }
    static Ptr erase(const Ptr& p,const std::string& k){
        if(!p)return p;
        if(k<p->entry.first){auto l=erase(p->left,k);return l==p->left?p:balance(clone(p,l,p->right));}
        if(p->entry.first<k){auto r=erase(p->right,k);return r==p->right?p:balance(clone(p,p->left,r));}
        if(!p->left)return p->right;
        if(!p->right)return p->left;
        auto q=p->right;while(q->left)q=q->left;
        return balance(clone(q,p->left,erase(p->right,q->entry.first)));
    }
    template<class It,class Measure>static Ptr build(It& it,size_t n,Measure& measure){
        if(!n)return {};
        auto left=build(it,n/2,measure);
        auto key=it->first;auto payload=measure(key,it->second);Value value=std::move(it->second);++it;
        auto right=build(it,n-n/2-1,measure);
        return node(std::move(key),std::move(value),payload,std::move(left),std::move(right));
    }
    explicit PersistentMap(Ptr p):root(std::move(p)){}
public:
    PersistentMap()=default;
    template<class Measure>explicit PersistentMap(Value::Record values,Measure measure){
        auto it=values.begin();root=build(it,values.size(),measure);
    }
    size_t size()const noexcept{return size(root);}
    bool empty()const noexcept{return !root;}
    size_t height()const noexcept{return h(root);}
    ValueSize cached_entries_size()const noexcept{return summary(root);}
    static uint64_t allocated_slots() noexcept{return allocations.load();}
    const Value* find_value(std::string_view key)const noexcept{
        auto p=root.get();while(p){
            if(key<p->entry.first)p=p->left.get();
            else if(p->entry.first<key)p=p->right.get();
            else return &p->entry.second;
        }return nullptr;
    }
    bool contains(std::string_view key)const noexcept{return find_value(key)!=nullptr;}
    const Value& at(std::string_view key)const{auto p=find_value(key);if(!p)throw std::out_of_range("record key");return *p;}
    PersistentMap set(const std::string& k,const Value& v,ValueSize m)const{return PersistentMap(insert(root,k,v,m));}
    PersistentMap drop(const std::string& k)const{return PersistentMap(erase(root,k));}
    class const_iterator{
        std::vector<const Node*> path;
        void descend(const Node* p){while(p){path.push_back(p);p=p->left.get();}}
    public:
        const_iterator()=default;
        explicit const_iterator(const Node* p){descend(p);}
        const auto& operator*()const{return path.back()->entry;}
        const auto* operator->()const{return &path.back()->entry;}
        const_iterator& operator++(){auto p=path.back();path.pop_back();descend(p->right.get());return *this;}
        bool operator==(const const_iterator& other)const{
            if(path.empty()||other.path.empty())return path.empty()==other.path.empty();
            return path.back()==other.path.back();
        }
    };
    const_iterator begin()const{return const_iterator(root.get());}
    const_iterator end()const{return {};}
};
// Record and Map reuse ordered physical nodes, never semantic kind or
// a Map witness. Record field-shape rules remain in the checked compiler.
struct RecordStorage final : Container {
    PersistentMap values;
    explicit RecordStorage(PersistentMap v):values(std::move(v)){}
};
struct MapStorage final : Container {
    PersistentMap values;
    std::shared_ptr<const TypeSpec> map_witness;
    MapStorage(PersistentMap v,std::shared_ptr<const TypeSpec> t):values(std::move(v)),map_witness(std::move(t)){}
};
struct SumStorage final : Container {
    std::shared_ptr<const TypeSpec> type;
    std::string case_id;
    Value payload;
    SumStorage(std::shared_ptr<const TypeSpec> t,std::string c,Value v)
        :type(std::move(t)),case_id(std::move(c)),payload(std::move(v)){}
};
}

inline const TypeSpec* Value::list_type_witness() const { return get<ListPtr>("list")->witness.get(); }
inline const std::shared_ptr<const TypeSpec>& Value::list_type_handle() const { return get<ListPtr>("list")->witness; }
inline const std::shared_ptr<const TypeSpec>& Value::map_type_handle() const { return get<MapPtr>("map").ptr->map_witness; }
inline const TypeSpec& Value::map_type() const { return *get<MapPtr>("map").ptr->map_witness; }
inline const detail::PersistentMap& Value::as_map() const { return get<MapPtr>("map").ptr->values; }
inline Value Value::sum(std::shared_ptr<const TypeSpec> type,std::string case_id,Value payload) {
    if(!type||type->kind!=TypeSpec::Kind::Sum)
        throw std::runtime_error("E_TYPE: expected complete finite sum witness");
    return Value(SumPtr(new detail::SumStorage(std::move(type),std::move(case_id),std::move(payload)),
                       [](detail::SumStorage* p) noexcept { detail::release_container(p); }));
}
inline const TypeSpec& Value::sum_type() const { return *get<SumPtr>("sum")->type; }
inline const std::string& Value::sum_case() const { return get<SumPtr>("sum")->case_id; }
inline const Value& Value::sum_payload() const { return get<SumPtr>("sum")->payload; }
inline const detail::PersistentList& Value::as_list() const { return get<ListPtr>("list")->values; }
inline const detail::PersistentMap& Value::as_record() const { return get<RecordPtr>("record")->values; }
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
        case ValueKind::Float: if(left->as_fixed_float()!=right->as_fixed_float())return false;break;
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
            auto j=y.begin();
            for(auto i=x.begin();i!=x.end();++i,++j)pending.emplace_back(&*i,&*j);
            break;
        }
        case ValueKind::Map: {
            if (left->container_identity()==right->container_identity()) break;
            if(left->map_type()!=right->map_type())return false;
            const auto& x=left->as_map();const auto& y=right->as_map();
            if(x.size()!=y.size())return false;
            auto j=y.begin();
            for(auto i=x.begin();i!=x.end();++i,++j){
                if(i->first!=j->first)return false;
                pending.emplace_back(&i->second,&j->second);
            }
            break;
        }
        case ValueKind::Record: {
            if (left->container_identity()==right->container_identity()) break;
            const auto& x=left->as_record();const auto& y=right->as_record();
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
