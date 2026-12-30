#include "value_ops.hpp"
#include "failure_domain.hpp"
#include "semantic_int.hpp"
#include "semantic_float.hpp"
#include <algorithm>
#include <climits>
#include <charconv>
#include <limits>
#include <unordered_map>
#include <unordered_set>

namespace bind {
namespace {
using K=ValueKind;
using T=TypeSpec::Kind;
[[noreturn]] void fail(const char* code,const char* message) { throw Error(code,message); }
void require(bool ok,const char* code,const char* message) {if (!ok) fail(code,message);}
const std::string& text(const Value& v) {
    require(v.kind()==K::Text,"E_TYPE","expected text");
    return v.as_text();
}
void bounded(ValueSize s) {
    require(s.nodes<=MAX_VALUE_NODES && s.bytes<=MAX_VALUE_BYTES &&
            s.depth<=MAX_VALUE_DEPTH,"E_RESOURCE","logical value resource limit");
}
size_t unicode_length(const std::string& s,bool decoding_bytes=false) {
    auto valid=[&](bool ok){if(decoding_bytes)domain_require(ok,FailureDomain::InvalidEncoding,"E_TYPE","invalid UTF-8 text");else require(ok,"E_TYPE","invalid UTF-8 text");};
    require(s.size()<=MAX_VALUE_BYTES,"E_RESOURCE","text limit");
    size_t count=0;
    for(size_t i=0;i<s.size();++count) {
        const auto c=static_cast<unsigned char>(s[i++]);
        if(c<0x80) continue;
        unsigned n=0,cp=0,minimum=0;
        if(c>=0xc2 && c<=0xdf) { n=1;cp=c&0x1f;minimum=0x80; }
        else if(c>=0xe0 && c<=0xef) {n=2;cp=c&0x0f;minimum=0x800;}
        else if(c>=0xf0 && c<=0xf4) {n=3;cp=c&0x07;minimum=0x10000;}
        else valid(false);
        valid(n<=s.size()-i);
        for(unsigned j=0;j<n;++j) {
            auto b=static_cast<unsigned char>(s[i++]);
            valid((b&0xc0)==0x80);
            cp=(cp<<6)|(b&0x3f);
        }
        valid(cp>=minimum && cp<=0x10ffff && !(cp>=0xd800&&cp<=0xdfff));
    }
    return count;
}

using Memo=std::unordered_map<const void*,ValueSize>;
ValueSize sum_witness_size(const Value&);
ValueSize complete_witness_size(const TypeSpec&);
Json inspect_type_witness(const TypeSpec&);
bool keyed(const Value& v){return v.kind()==K::Record||v.kind()==K::Map;}
size_t keyed_size(const Value& v){return v.kind()==K::Map?v.as_map().size():v.as_record().size();}
const Value* keyed_find(const Value& v,const std::string& k){
    return (v.kind()==K::Map?v.as_map():v.as_record()).find_value(k);
}

ValueSize measure(const Value& v,Memo& memo,size_t level) {
    require(level<=MAX_VALUE_DEPTH,"E_RESOURCE","value depth limit");
    switch(v.kind()) {
    case K::Unit:case K::Bool:case K::I64:case K::Ref:return {1,8,0};
    case K::FixedInt:case K::Float:return {1,8,0};
    case K::Text: {
        const auto& s=v.as_text();
        unicode_length(s);
        ValueSize out{1,s.size()+8,0};bounded(out);return out;
    }
    case K::List:case K::Record:case K::Sum:case K::Map:break;
    }
    const void* key=v.container_identity();
    if(auto it=memo.find(key);it!=memo.end()) {
        require(level+it->second.depth<=MAX_VALUE_DEPTH,"E_RESOURCE","value depth limit");
        return it->second;
    }
    ValueSize out{1,8,0};
    auto child=[&](const Value& x) {
        const auto a=measure(x,memo,level+1);
        out.nodes+=a.nodes;out.bytes+=a.bytes;
        out.depth=std::max(out.depth,1+a.depth);bounded(out);
    };
    if(v.kind()==K::List) {
        if(auto* t=v.list_type_witness()){
            auto witness=complete_witness_size(*t);out.nodes+=witness.nodes;out.bytes+=witness.bytes;bounded(out);
        }
        require(v.as_list().size()<MAX_VALUE_NODES,"E_RESOURCE","list length limit");
        const auto entries=v.as_list().cached_elements_size();
        out.nodes+=entries.nodes;out.bytes+=entries.bytes;out.depth=entries.depth;
        require(level+out.depth<=MAX_VALUE_DEPTH,"E_RESOURCE","value depth limit");bounded(out);
    } else if(v.kind()==K::Sum) {
        const auto witness=sum_witness_size(v);
        out.nodes+=witness.nodes;out.bytes+=witness.bytes;bounded(out);
        child(v.sum_payload());
    } else if(v.kind()==K::Map){
        // Every node caches exact logical occurrence metrics, including
        // key bytes and nested payloads, computed on trusted construction.
        // Physical sharing must never discount user-visible resource caps.
        const auto witness=complete_witness_size(v.map_type());out.nodes+=witness.nodes;out.bytes+=witness.bytes;bounded(out);
        const auto& values=v.as_map();
        require(values.size()<MAX_VALUE_NODES,"E_RESOURCE","keyed collection length limit");
        const auto entries=values.cached_entries_size();
        out.nodes+=entries.nodes;out.bytes+=entries.bytes;out.depth=entries.depth;
        require(level+out.depth<=MAX_VALUE_DEPTH,"E_RESOURCE","value depth limit");bounded(out);
    } else {
        const auto& values=v.as_record();
        require(values.size()<MAX_VALUE_NODES,"E_RESOURCE","keyed collection length limit");
        const auto entries=values.cached_entries_size();
        out.nodes+=entries.nodes;out.bytes+=entries.bytes;out.depth=entries.depth;
        require(level+out.depth<=MAX_VALUE_DEPTH,"E_RESOURCE","value depth limit");bounded(out);
    }
    memo.emplace(key,out);return out;
}

Value from_json_impl(const Json& j,size_t depth,size_t& nodes,size_t& bytes) {
    auto add=[&](size_t n) {
        bytes+=n; bounded({nodes,bytes,depth});
    };
    ++nodes;add(8);
    if(j.is_null())return {};
    if(j.is_bool())return Value::boolean(j.as_bool());
    if(j.is_int())return Value::i64(j.as_int());
    if(j.is_text()) { unicode_length(j.as_text());add(j.as_text().size());return Value::text(j.as_text()); }
    if(j.is_array()) {
        require(j.as_array().size()<=MAX_VALUE_NODES-nodes,"E_RESOURCE","list length limit");
        std::vector<Value> x;x.reserve(j.as_array().size());
        for(auto& item:j.as_array())x.push_back(from_json_impl(item,depth+1,nodes,bytes));
        return Value::list(std::move(x));
    }
    if(j.is_object()) {
        require(j.as_object().size()<=MAX_VALUE_NODES-nodes,"E_RESOURCE","record length limit");
        std::map<std::string,Value> x;
        for(auto& [k,item]:j.as_object()) {
            unicode_length(k);add(k.size()+8);x.emplace(k,from_json_impl(item,depth+1,nodes,bytes));
        }
        return Value::record(std::move(x));
    }
    fail("E_TYPE","unsupported JSON type");
}

Json to_json_impl(const Value& v,bool inspect) {
    switch(v.kind()) {
    case K::Unit:return nullptr;
    case K::Bool:return v.as_bool();
    case K::I64:return v.as_i64();
    case K::Float:require(inspect,"E_TYPE","float requires explicit typed transport");return inspect_float(v);
    case K::FixedInt:require(inspect,"E_TYPE","fixed integer requires explicit typed transport");return inspect_integer(v);
    case K::Text:return v.as_text();
    case K::List:{
        Json::Array r; r.reserve(v.as_list().size());
        for(auto& x:v.as_list())r.push_back(to_json_impl(x,inspect));
        return r;
    }
    case K::Record:{
        Json::Object r;
        for(auto& [k,x]:v.as_record())r.emplace(k,to_json_impl(x,inspect));
        return r;
    }
    case K::Map:{
        require(inspect,"E_TYPE","typed map requires explicit typed transport");
        Json::Object values;
        for(auto& [k,x]:v.as_map())values.emplace(k,to_json_impl(x,true));
        return Json::Object{{"entries",std::move(values)},{"type",inspect_type_witness(v.map_type())}};
    }
    case K::Sum:
        require(inspect,"E_TYPE","sum requires explicit typed transport");
        return Json::Object{{"case",v.sum_case()},{"value",to_json_impl(v.sum_payload(),true)}};
    case K::Ref:{
        require(inspect,"E_TYPE","heap reference is not portable JSON");
        const auto r=v.as_ref();
        require(r.id<=INT64_MAX&&r.heap<=INT64_MAX,"E_RESOURCE","reference identity limit");
        return Json::Object{{"$ref",int64_t(r.id)},{"heap",int64_t(r.heap)}};
    }
    }
    fail("E_TYPE","unknown value type");
}
// Exact preflight for generic JSON serialization. It counts logical
// occurrences, including shared subtrees, without materializing the expanded
// JSON tree first. Quotes/backslashes/control escapes match json.cpp.
void json_output_size(const Value& v,size_t& n,size_t depth=0){
    require(depth<=MAX_VALUE_DEPTH,"E_RESOURCE","JSON output nesting limit");
    auto add=[&](size_t bytes){require(bytes<=MAX_VALUE_BYTES-8-n,"E_RESOURCE","JSON text expansion limit");n+=bytes;};
    auto quote=[&](const std::string& s){
        (void)unicode_length(s);add(2);
        for(unsigned char ch:s)add(ch=='"'||ch=='\\'||ch=='\n'||ch=='\r'||ch=='\t'?2:ch<32?6:1);
    };
    switch(v.kind()){
    case K::Unit:add(4);return;
    case K::Bool:add(v.as_bool()?4:5);return;
    case K::I64:add(std::to_string(v.as_i64()).size());return;
    case K::Float:fail("E_TYPE","float requires explicit typed transport");
    case K::FixedInt:fail("E_TYPE","fixed integer requires explicit typed transport");
    case K::Sum:fail("E_TYPE","sum requires explicit typed transport");
    case K::Map:fail("E_TYPE","typed map requires explicit typed transport");
    case K::Text:quote(v.as_text());return;
    case K::List:{
        add(2);bool first=true;for(auto& x:v.as_list()){if(!first)add(1);first=false;json_output_size(x,n,depth+1);}return;
    }
    case K::Record:{
        add(2);bool first=true;for(auto& [k,x]:v.as_record()){
            if(!first)add(1);
            first=false;quote(k);add(1);json_output_size(x,n,depth+1);
        }return;
    }
    case K::Ref:fail("E_TYPE","heap reference is not portable JSON");
    }
}
std::pair<size_t,size_t> slice_bounds(size_t length,const Value& start,const Value& end){
    auto lo=checked_integer(start),hi=checked_integer(end);
    domain_require(lo>=0&&hi>=lo&&uint64_t(hi)<=length,FailureDomain::Bounds,"E_BOUNDS","invalid half-open slice");
    return {size_t(lo),size_t(hi)};
}
Value boolean(bool b){return Value::boolean(b);}
void arity(const std::vector<Value>& a,size_t expected) {
    require(a.size()==expected,"E_RUNTIME","invalid primitive argument count");
}
bool is_kind(const Value& v,K k){return v.kind()==k;}
Ref cell_ref(const Value& v,Heap& heap) {
    require(v.kind()==K::Ref,"E_TYPE","expected data cell");
    auto r=v.as_ref();require(heap.kind(r)=="cell","E_TYPE","expected data cell");return r;
}

TypeSpec scalar(T kind) { TypeSpec t;t.kind=kind;return t; }
constexpr size_t MAX_RUNTIME_TYPE_NODES=16384, MAX_RUNTIME_TYPE_BYTES=1024*1024;
struct TypeMeter {
    size_t nodes=0,bytes=0;
    void add(size_t n,size_t b,size_t depth){
        require(depth<=160&&n<=MAX_RUNTIME_TYPE_NODES-nodes&&
                b<=MAX_RUNTIME_TYPE_BYTES-bytes,"E_RESOURCE","runtime type size/depth limit");
        nodes+=n;bytes+=b;
    }
};
void measure_type(const TypeSpec& t,TypeMeter& meter,size_t depth=0){
    meter.add(1,24+t.name.size(),depth);
    for(auto& k:t.keys)meter.add(0,8+k.size(),depth);
    for(auto& k:t.quantified)meter.add(0,8+k.size(),depth);
    for(auto& item:t.items)measure_type(item,meter,depth+1);
}
// Witness is always the complete sum. Limits include all inactive cases.
void require_supported_sum_witness(const TypeSpec& t,size_t depth=0){
    require(depth<=160,"E_RESOURCE","sum witness nesting limit");
    // Nested separately quantified closure types are not part of the
    // initial sum witness profile. In particular, a name in that independent
    // binder must never be resolved using the enclosing activation's T.
    require(t.quantified.empty(),"E_TARGET_UNSUPPORTED","nested quantified type in finite sum witness");
    for(const auto& child:t.items)require_supported_sum_witness(child,depth+1);
}
void require_closed_type(const TypeSpec& t,size_t depth=0){
    require(depth<=160,"E_RESOURCE","sum witness nesting limit");
    require(t.quantified.empty(),"E_TARGET_UNSUPPORTED","nested quantified type in finite sum witness");
    require(t.kind!=T::Variable&&t.kind!=T::Quantified,
            "E_TYPE","sum witness contains an unresolved type variable");
    if(t.kind==T::List||t.kind==T::Map){
        require(t.items.size()==1&&t.keys.empty()&&t.name.empty(),"E_TYPE","invalid complete collection type witness");
    }
    if(t.kind==T::Sum){
        require(!t.keys.empty()&&t.keys.size()==t.items.size()&&
           std::is_sorted(t.keys.begin(),t.keys.end())&&std::adjacent_find(t.keys.begin(),t.keys.end())==t.keys.end(),
           "E_TYPE","invalid complete finite sum witness");
        for(const auto& k:t.keys){require(!k.empty(),"E_TYPE","empty stable sum case");unicode_length(k);}
    }
    for(const auto& child:t.items)require_closed_type(child,depth+1);
}
ValueSize complete_witness_size(const TypeSpec& t){
    TypeMeter m;measure_type(t,m);require_closed_type(t);return {m.nodes,m.bytes,0};
}
Json inspect_type_witness(const TypeSpec& t){
    switch(t.kind){
    case T::Any:return "any";case T::Unit:return "unit";case T::I64:return "i64";
    case T::Bool:return "bool";case T::Text:return "text";
    case T::Context:return "context";case T::Group:return "group";case T::Task:return "task";
    case T::Float:return canonical_float_json(FloatType{t.int_bits});
    case T::FixedInt:return canonical_integer_json(IntType{t.int_bits,t.int_signed});
    case T::List:return Json::Object{{"list",inspect_type_witness(t.items.at(0))}};
    case T::Map:return Json::Object{{"map",inspect_type_witness(t.items.at(0))}};
    case T::Cell:return Json::Object{{"cell",inspect_type_witness(t.items.at(0))}};
    case T::Record:case T::Sum:{
        Json::Object fields;
        for(size_t i=0;i<t.keys.size();++i)fields.emplace(t.keys[i],inspect_type_witness(t.items.at(i)));
        return Json::Object{{t.kind==T::Record?"record":"sum",std::move(fields)}};
    }
    case T::Closure:{
        Json::Object params;
        for(size_t i=0;i<t.keys.size();++i)params.emplace(t.keys[i],inspect_type_witness(t.items.at(i)));
        Json::Object c{{"params",std::move(params)},{"returns",inspect_type_witness(t.items.back())}};
        if(!t.name.empty())c.emplace("target",t.name);
        return Json::Object{{"closure",std::move(c)}};
    }
    case T::OpaqueRef:
        if(t.name.starts_with("resource:"))return Json::Object{{"resource",t.name.substr(9)}};
        return Json::Object{{"opaque_inspection",t.name}};
    case T::Variable:case T::Quantified:break;
    }
    fail("E_TYPE","unresolved collection witness inspection");
}
size_t case_index(const TypeSpec& witness,const std::string& name){
    require(witness.kind==T::Sum,"E_TYPE","expected finite sum witness");
    auto it=std::lower_bound(witness.keys.begin(),witness.keys.end(),name);
    require(it!=witness.keys.end()&&*it==name,"E_MATCH","unknown stable sum case");
    const auto idx=size_t(it-witness.keys.begin());
    require(idx<witness.items.size(),"E_TYPE","incomplete sum witness");
    return idx;
}
ValueSize sum_witness_size(const Value& v){
    TypeMeter m;measure_type(v.sum_type(),m);require_closed_type(v.sum_type());
    (void)case_index(v.sum_type(),v.sum_case());unicode_length(v.sum_case());
    return {m.nodes,m.bytes+v.sum_case().size()+8,0};
}
void remember_type(TypeBindings& bindings,const std::string& key,TypeSpec&& value){
    require(bindings.size()<1024,"E_RESOURCE","runtime generic binding count limit");
    TypeMeter size;
    for(auto& [k,t]:bindings){size.add(0,8+k.size(),0);measure_type(t,size);}
    size.add(0,8+key.size(),0);measure_type(value,size);
    bindings.emplace(key,std::move(value));
}
void remember_type(TypeBindings& bindings,const std::string& key,const TypeSpec& value){
    require(bindings.size()<1024,"E_RESOURCE","runtime generic binding count limit");
    TypeMeter size;
    for(auto& [k,t]:bindings){size.add(0,8+k.size(),0);measure_type(t,size);}
    size.add(0,8+key.size(),0);measure_type(value,size);
    // Copy only after the whole accumulated witness fits its budget.
    bindings.emplace(key,value);
}
using SeenRefs=std::set<std::pair<uint64_t,uint64_t>>;
TypeSpec infer(const Value& v,size_t depth,const Heap* heap,SeenRefs& seen,TypeMeter& meter) {
    meter.add(1,24,depth);
    switch(v.kind()){
    case K::Unit:return scalar(T::Unit);
    case K::Bool:return scalar(T::Bool);
    case K::I64:return scalar(T::I64);
    case K::Float:{auto t=scalar(T::Float);t.int_bits=v.as_fixed_float().width;return t;}
    case K::FixedInt:{auto x=v.as_fixed_int();auto t=scalar(T::FixedInt);t.int_bits=x.width;t.int_signed=x.is_signed;return t;}
    case K::Text:return scalar(T::Text);
    case K::Ref:{
        // An erased heap reference is never "any" just because its carrier
        // is opaque. Data cells retain their content type; recursive cells
        // terminate at a kind-specific opaque reference marker.
        auto t=scalar(T::OpaqueRef);
        if(!heap)return t;
        const auto r=v.as_ref();t.name=heap->kind(r);meter.add(0,t.name.size(),depth);
        if(t.name=="cell"&&seen.emplace(r.heap,r.id).second){
            t.kind=T::Cell;t.name.clear();
            t.items.push_back(infer(heap->get(r),depth+1,heap,seen,meter));
            seen.erase({r.heap,r.id});
        }
        return t;
    }
    case K::Sum:{
        // Inference must retain even the inactive cases of a witnessed sum.
        // Never infer the type from just the selected payload.
        TypeMeter full;measure_type(v.sum_type(),full,depth);
        meter.add(full.nodes-1,full.bytes-24,depth);
        return v.sum_type();
    }
    case K::Map:{
        TypeMeter full;measure_type(v.map_type(),full,depth);require_closed_type(v.map_type());
        meter.add(full.nodes-1,full.bytes-24,depth);return v.map_type();
    }
    case K::List:{
        if(auto* witness=v.list_type_witness()){
            TypeMeter full;measure_type(*witness,full,depth);require_closed_type(*witness);
            meter.add(full.nodes-1,full.bytes-24,depth);return *witness;
        }
        auto t=scalar(T::List);
        TypeSpec item;TypeMeter child;
        if (!v.as_list().empty()) {
            auto it=v.as_list().begin();item=infer(*it,depth+1,heap,seen,child);++it;
            for(;it!=v.as_list().end();++it){
                TypeMeter other;
                if(infer(*it,depth+1,heap,seen,other)!=item){item=TypeSpec{};child={};break;}
            }
        }
        if(child.nodes==0)child.add(1,24,depth+1);
        meter.add(child.nodes,child.bytes,depth+1);
        t.items.push_back(std::move(item));return t;
    }
    case K::Record:{
        auto t=scalar(T::Record);
        require(v.as_record().size()<=MAX_RUNTIME_TYPE_NODES-meter.nodes,"E_RESOURCE","runtime type size limit");
        for(auto& [k,item]:v.as_record()){
            meter.add(0,8+k.size(),depth);t.keys.push_back(k);
            t.items.push_back(infer(item,depth+1,heap,seen,meter));
        }
        return t;
    }
    }
    fail("E_TYPE","unknown type");
}
TypeSpec infer_value(const Value& v,const Heap* heap,size_t depth=0){
    SeenRefs seen;TypeMeter meter;return infer(v,depth,heap,seen,meter);
}

// A named closure contract must describe the actual remaining stable ports
// AND their declared types/result, even when the value crossed an any boundary.
// Captured values solve generic variables before remaining signature matching.
// This retains explicitly dynamic any compatibility, not a concrete proof.
TypeSpec expected_shape_impl(const TypeSpec& e,const TypeBindings& outer,
                             const std::set<std::string>& quantified,TypeMeter& meter,size_t depth){
    if(e.kind==T::Variable){
        if(quantified.contains(e.name)){
            measure_type(e,meter,depth);auto q=e;q.kind=T::Quantified;return q;
        }
        if(auto it=outer.find(e.name);it!=outer.end()){
            // Repeated substitution contributes its full logical size each
            // time; never copy an unbounded expanded witness first.
            measure_type(it->second,meter,depth);return it->second;
        }
        measure_type(e,meter,depth);return e;
    }
    meter.add(1,24+e.name.size(),depth);
    for(auto& k:e.keys)meter.add(0,8+k.size(),depth);
    for(auto& k:e.quantified)meter.add(0,8+k.size(),depth);
    TypeSpec result;result.kind=e.kind;result.name=e.name;result.keys=e.keys;
    result.quantified=e.quantified;result.int_bits=e.int_bits;result.int_signed=e.int_signed;
    for(auto& x:e.items)result.items.push_back(expected_shape_impl(x,outer,quantified,meter,depth+1));
    return result;
}
TypeSpec expected_shape(const TypeSpec& e,const TypeBindings& outer,
                        const std::set<std::string>& quantified,size_t depth=0){
    TypeMeter meter;
    return expected_shape_impl(e,outer,quantified,meter,depth);
}
bool has_free_variable(const TypeSpec& t){
    if(t.kind==T::Variable)return true;
    for(auto& x:t.items)if(has_free_variable(x))return true;
    return false;
}
bool signature_match(const TypeSpec& a,const TypeSpec& e,TypeBindings& actual,
                     TypeBindings& outer,size_t depth=0,bool from_binding=false,bool strict=false){
    require(depth<=160,"E_RESOURCE","signature type depth limit");
    if(a.kind==T::Variable&&!from_binding){
        const auto it=actual.find(a.name);
        if(it!=actual.end())return signature_match(it->second,e,actual,outer,depth+1,true,strict);
        // No concrete evidence exists if both sides are unbound generic
        // variables. Do not arbitrarily bind two unrelated scopes.
        if(has_free_variable(e))return false;
        remember_type(actual,a.name,e);return true;
    }
    if(e.kind==T::Variable){
        auto it=outer.find(e.name);
        if(it!=outer.end())return signature_match(a,it->second,actual,outer,depth+1,from_binding,strict);
        if(a.kind==T::Variable||a.kind==T::Quantified||has_free_variable(a))return false;
        remember_type(outer,e.name,a);return true;
    }
    if(e.kind==T::Quantified||a.kind==T::Quantified)return a==e;
    if(a.kind==T::Any||e.kind==T::Any)return strict?a==e:true;
    if((a.kind==T::Sum&&e.kind==T::Sum)||(a.kind==T::Map&&e.kind==T::Map))strict=true;
    if(a.kind!=e.kind||a.keys!=e.keys||a.items.size()!=e.items.size())return false;
    if((a.kind==T::FixedInt||a.kind==T::Float)&&(a.int_bits!=e.int_bits||a.int_signed!=e.int_signed))return false;
    if(a.kind==T::Closure){
        if(!e.name.empty()&&a.name!=e.name)return false;
        // Nested closure quantifiers introduce a fresh rank-1 binder; only
        // exact signatures are accepted at this deeper dynamic boundary.
        if(!a.quantified.empty()||!e.quantified.empty())return a==e;
    }
    if(a.kind==T::OpaqueRef&&!e.name.empty()&&a.name!=e.name)return false;
    for(size_t i=0;i<a.items.size();++i)
        if(!signature_match(a.items[i],e.items[i],actual,outer,depth+1,from_binding,strict))return false;
    return true;
}
bool sum_shape_match(const TypeSpec& a,const TypeSpec& e,TypeBindings& inferred,size_t depth){
    require(depth<=160,"E_RESOURCE","sum witness comparison depth limit");
    if(e.kind==T::Variable){
        auto it=inferred.find(e.name);
        if(it==inferred.end()){remember_type(inferred,e.name,a);return true;}
        return a==it->second;
    }
    if(a.kind!=e.kind||a.name!=e.name||a.keys!=e.keys||a.quantified!=e.quantified||
       a.int_bits!=e.int_bits||a.int_signed!=e.int_signed||a.items.size()!=e.items.size())return false;
    for(size_t i=0;i<a.items.size();++i)
        if(!sum_shape_match(a.items[i],e.items[i],inferred,depth+1))return false;
    return true;
}
bool typed_list_shape_match(const TypeSpec& actual,const TypeSpec& formal,TypeBindings& inferred,size_t depth){
    require(depth<=160,"E_RESOURCE","typed list witness comparison depth limit");
    if(formal.kind==T::Variable){
        if(auto it=inferred.find(formal.name);it!=inferred.end())return typed_list_shape_match(actual,it->second,inferred,depth+1);
        remember_type(inferred,formal.name,actual);return true;
    }
    if(formal.kind==T::Any)return true; // retain actual witness, no implicit narrowing of actual Any
    if(formal.kind==T::Map||formal.kind==T::Sum)return sum_shape_match(actual,formal,inferred,depth+1);
    if(actual.kind!=formal.kind||actual.name!=formal.name||actual.keys!=formal.keys||
       actual.quantified!=formal.quantified||actual.int_bits!=formal.int_bits||actual.int_signed!=formal.int_signed||
       actual.items.size()!=formal.items.size())return false;
    for(size_t i=0;i<actual.items.size();++i)
        if(!typed_list_shape_match(actual.items[i],formal.items[i],inferred,depth+1))return false;
    return true;
}
// The shared solver also resolves a closure's captured generic parameters
// before signature matching. Keep the same nested recursion depth.
TypeBindings solve_impl(std::span<const std::pair<const Value*,const TypeSpec*>>, const Heap&, TypeBindings, size_t);
bool matches(const Value& v,const TypeSpec& t,TypeBindings& inferred,const Heap& heap,size_t depth) {
    require(depth<=160,"E_RESOURCE","runtime type nesting limit");
    switch(t.kind){
    case T::Any:return true;
    case T::Unit:return v.kind()==K::Unit;
    case T::Bool:return v.kind()==K::Bool;
    case T::Text:return v.kind()==K::Text;
    case T::I64:return v.kind()==K::I64;
    case T::Float:return v.kind()==K::Float&&v.as_fixed_float().width==t.int_bits;
    case T::FixedInt:{
        if(v.kind()!=K::FixedInt)return false;
        auto x=v.as_fixed_int();return x.width==t.int_bits&&x.is_signed==t.int_signed;
    }
    case T::Group:case T::Task:case T::Context:return v.kind()==K::I64 && v.as_i64()>0;
    case T::Variable:{
        auto it=inferred.find(t.name);
        if(it==inferred.end()){remember_type(inferred,t.name,infer_value(v,&heap,depth+1));return true;}
        return matches(v,it->second,inferred,heap,depth+1);
    }
    case T::List:
        if(v.kind()!=K::List)return false;
        if(auto* witness=v.list_type_witness())if(!typed_list_shape_match(*witness,t,inferred,depth+1))return false;
        for(auto& x:v.as_list())if(!matches(x,t.items.at(0),inferred,heap,depth+1))return false;
        return true;
    case T::Map:{
        if(v.kind()!=K::Map||!sum_shape_match(v.map_type(),t,inferred,depth+1))return false;
        for(auto& [_,x]:v.as_map())if(!matches(x,t.items.at(0),inferred,heap,depth+1))return false;
        return true;
    }
    case T::Record:{
        if(v.kind()!=K::Record||v.as_record().size()!=t.keys.size())return false;
        for(size_t i=0;i<t.keys.size();++i){
            auto item=v.as_record().find_value(t.keys[i]);
            if(!item||!matches(*item,t.items.at(i),inferred,heap,depth+1))return false;
        }
        return true;
    }
    case T::Sum:{
        if(v.kind()!=K::Sum)return false;
        const auto& witness=v.sum_type();
        if(!sum_shape_match(witness,t,inferred,depth+1))return false;
        const auto selected=case_index(witness,v.sum_case());
        TypeBindings witness_vars;
        return matches(v.sum_payload(),witness.items[selected],witness_vars,heap,depth+1);
    }
    case T::Cell:
        return v.kind()==K::Ref&&heap.kind(v.as_ref())=="cell"&&
               matches(heap.get(v.as_ref()),t.items.at(0),inferred,heap,depth+1);
    case T::Closure:{
        if(v.kind()!=K::Ref||heap.kind(v.as_ref())!="closure")return false;
        auto cl=heap.closure(v.as_ref());
        if(!cl.program||cl.target>=cl.program->functions.size())return false;
        const auto& fn=cl.program->functions[cl.target];
        if(!t.name.empty()&&t.name!=fn.id)return false;
        std::vector<std::string> remaining;
        TypeBindings actual;
        std::vector<TypeSpec> params, captured_types;
        std::vector<Value> captured_values;
        for(uint32_t i=0;i<fn.ports.size();++i){
            auto declared=decode_type(fn.param_types.at(i),fn.type_params);
            if(auto cap=cl.captures.find(i);cap!=cl.captures.end()){
                if(heap.kind(cap->second)!="binding")return false;
                auto value=heap.get(cap->second);
                if(fn.type_params.empty()){
                    if(!matches(value,declared,actual,heap,depth+1))return false;
                }else{
                    captured_values.push_back(std::move(value));
                    captured_types.push_back(std::move(declared));
                }
            }else{remaining.push_back(fn.ports[i]);params.push_back(std::move(declared));}
        }
        if(!fn.type_params.empty()){
            std::vector<std::pair<const Value*,const TypeSpec*>> evidence;
            evidence.reserve(captured_values.size());
            for(size_t i=0;i<captured_values.size();++i)
                evidence.emplace_back(&captured_values[i],&captured_types[i]);
            try{actual=solve_impl(evidence,heap,{},depth+1);}
            catch(const Error& e){if(e.code=="E_TYPE")return false;throw;}
        }
        if(remaining!=t.keys||t.items.size()!=params.size()+1)return false;
        std::set<std::string> quantified(t.quantified.begin(),t.quantified.end());
        for(size_t i=0;i<params.size();++i){
            auto expect=expected_shape(t.items[i],inferred,quantified,depth+1);
            if(!signature_match(params[i],expect,actual,inferred,depth+1))return false;
        }
        auto returns=decode_type(fn.returns,fn.type_params);
        if(!fn.typed_exits&&fn.exits!=std::vector<std::string>{"value"}){
            auto wrapped=scalar(T::Record);wrapped.keys={"reason","value"};
            wrapped.items.push_back(scalar(T::Text));wrapped.items.push_back(std::move(returns));
            returns=std::move(wrapped);
        }
        auto expected=expected_shape(t.items.back(),inferred,quantified,depth+1);
        return signature_match(returns,expected,actual,inferred,depth+1);
    }
    case T::OpaqueRef:return v.kind()==K::Ref&&(t.name.empty()||heap.kind(v.as_ref())==t.name);
    case T::Quantified:return false;
    }
    return false;
}
// An incomplete runtime type is not a TypeSpec::Any.  Evidence stores a
// shallow type head plus independent children, including holes.  Exact
// typed witnesses (all inactive Sum cases included) are kept separately
// from inferred shapes.  Solve all constraints before validating operands.
struct PartialType {
    bool known=false, conflict=false;
    TypeSpec head;
    std::vector<PartialType> children;
};
TypeSpec type_head(const TypeSpec& t){
    TypeSpec out;out.kind=t.kind;out.name=t.name;out.keys=t.keys;
    out.quantified=t.quantified;out.int_bits=t.int_bits;out.int_signed=t.int_signed;
    return out;
}
PartialType partial_head(T kind){
    PartialType p;p.known=true;p.head=scalar(kind);return p;
}
PartialType exact_partial(const TypeSpec& t,size_t depth=0){
    require(depth<=160,"E_RESOURCE","generic evidence depth limit");
    PartialType out;out.known=true;out.head=type_head(t);
    out.children.reserve(t.items.size());
    for(auto& x:t.items)out.children.push_back(exact_partial(x,depth+1));
    return out;
}
void measure_partial(const PartialType& p,TypeMeter& m,size_t depth=0){
    m.add(1,24+p.head.name.size(),depth);
    for(auto& k:p.head.keys)m.add(0,8+k.size(),depth);
    for(auto& k:p.head.quantified)m.add(0,8+k.size(),depth);
    for(auto& c:p.children)measure_partial(c,m,depth+1);
}
void merge_partial(PartialType& a,PartialType b,size_t depth=0){
    require(depth<=160,"E_RESOURCE","generic evidence merge depth limit");
    if(a.conflict||b.conflict){a={};a.conflict=true;return;}
    if(!b.known)return;
    if(!a.known){a=std::move(b);return;}
    if(a.head!=b.head||a.children.size()!=b.children.size()){
        a={};a.conflict=true;return;
    }
    for(size_t i=0;i<a.children.size();++i)merge_partial(a.children[i],std::move(b.children[i]),depth+1);
}
bool has_conflict(const PartialType& p){
    if(p.conflict)return true;
    return std::any_of(p.children.begin(),p.children.end(),[](const auto& x){return has_conflict(x);});
}
std::optional<TypeSpec> finish_partial(const PartialType& p,size_t depth=0){
    require(depth<=160,"E_RESOURCE","generic evidence completion depth limit");
    if(!p.known||p.conflict)return std::nullopt;
    auto t=p.head;
    for(auto& child:p.children){
        auto c=finish_partial(child,depth+1);
        if(!c)return std::nullopt;
        t.items.push_back(std::move(*c));
    }
    return t;
}
struct InferenceWork {
    size_t remaining=8*MAX_VALUE_NODES;
    void visit(size_t depth){
        require(depth<=160&&remaining>0,"E_RESOURCE","generic evidence work/depth limit");
        --remaining;
    }
};
// Construct a partial shape of an erased value.  An empty raw list has a
// known List head and a missing child.  Heterogeneous raw list elements
// supply no unique child type; they are still validated against an exact
// solved formal type before execution.  No raw value implies explicit Any.
PartialType infer_partial_value(const Value& v,const Heap& heap,SeenRefs& seen,InferenceWork& work,size_t depth){
    work.visit(depth);
    switch(v.kind()){
    case K::Unit:return partial_head(T::Unit);
    case K::Bool:return partial_head(T::Bool);
    case K::I64:return partial_head(T::I64);
    case K::Text:return partial_head(T::Text);
    case K::Float:{auto p=partial_head(T::Float);p.head.int_bits=v.as_fixed_float().width;return p;}
    case K::FixedInt:{
        auto x=v.as_fixed_int();auto p=partial_head(T::FixedInt);
        p.head.int_bits=x.width;p.head.int_signed=x.is_signed;return p;
    }
    case K::Ref:{
        auto r=v.as_ref();auto p=partial_head(T::OpaqueRef);p.head.name=heap.kind(r);
        if(p.head.name=="cell"&&seen.emplace(r.heap,r.id).second){
            p=partial_head(T::Cell);
            p.children.push_back(infer_partial_value(heap.get(r),heap,seen,work,depth+1));
            seen.erase({r.heap,r.id});
        }
        return p;
    }
    case K::Sum:{
        TypeMeter m;measure_type(v.sum_type(),m);require_closed_type(v.sum_type());
        return exact_partial(v.sum_type(),depth);
    }
    case K::Map:{
        TypeMeter m;measure_type(v.map_type(),m);require_closed_type(v.map_type());
        return exact_partial(v.map_type(),depth);
    }
    case K::List:{
        if(auto* witness=v.list_type_witness()){
            TypeMeter m;measure_type(*witness,m);require_closed_type(*witness);
            return exact_partial(*witness,depth);
        }
        auto p=partial_head(T::List);PartialType item;
        bool mixed=false;
        for(auto& x:v.as_list()){
            auto e=infer_partial_value(x,heap,seen,work,depth+1);
            merge_partial(item,std::move(e),depth+1);
            if(has_conflict(item)){
                // An erased heterogeneous value is not evidence for
                // universal Any.  Keep List shape, let exact contexts
                // or a later witness supply a type, validate every item.
                mixed=true;break;
            }
            TypeMeter merged;measure_partial(item,merged,depth+1);
        }
        p.children.push_back(mixed?PartialType{}:std::move(item));
        TypeMeter m;measure_partial(p,m,depth);return p;
    }
    case K::Record:{
        auto p=partial_head(T::Record);
        require(v.as_record().size()<MAX_RUNTIME_TYPE_NODES,"E_RESOURCE","generic record evidence size limit");
        TypeMeter m;m.add(1,24,depth);
        for(auto& [k,x]:v.as_record()){
            m.add(0,8+k.size(),depth);
            auto c=infer_partial_value(x,heap,seen,work,depth+1);
            measure_partial(c,m,depth+1);
            p.head.keys.push_back(k);p.children.push_back(std::move(c));
        }
        return p;
    }
    }
    fail("E_TYPE","unknown generic evidence value");
}
struct GenericConstraints {
    struct Constraint {PartialType partial;std::optional<TypeSpec> exact;};
    std::map<std::string,Constraint,std::less<>> constraints;
    const TypeBindings& seeded;
    InferenceWork& work;
    const Heap& heap;
    std::vector<std::pair<const Value*,const TypeSpec*>> closures;
    // Cells produce temporary Values; closure deferrals retain immutable
    // snapshots by value and preserve stable heap identity.
    std::vector<std::pair<Value,const TypeSpec*>> nested_closures;
    void bounded_constraints()const{
        TypeMeter m;
        for(auto& [name,c]:constraints){
            m.add(0,8+name.size(),0);measure_partial(c.partial,m);
            if(c.exact)measure_type(*c.exact,m);
        }
    }

    void positive(const std::string& name,PartialType p){
        if(seeded.contains(name))return;
        require(constraints.size()<1024||constraints.contains(name),"E_RESOURCE","generic constraint count limit");
        auto& dest=constraints[name];
        merge_partial(dest.partial,std::move(p));
        bounded_constraints();
    }
    void exact(const std::string& name,const TypeSpec& p){
        if(auto it=seeded.find(name);it!=seeded.end()){
            require(it->second==p,"E_TYPE","generic complete witness contradicts checked binding");return;
        }
        require(constraints.size()<1024||constraints.contains(name),"E_RESOURCE","generic constraint count limit");
        auto& dest=constraints[name];
        if(dest.exact)require(*dest.exact==p,"E_TYPE","incompatible complete generic type witnesses");
        else{TypeMeter m;measure_type(p,m);dest.exact=p;}
        bounded_constraints();
    }
    // Collect directly from a trusted complete Sum descriptor.  Its Any
    // children, when explicitly declared, are exact rather than holes.
    void exact_shape(const TypeSpec& concrete,const TypeSpec& formal,size_t depth,bool allow_any=false){
        work.visit(depth);
        if(formal.kind==T::Variable){
            // An explicitly solved dynamic List element view may accept
            // a narrower actual witness; keep that actual witness intact.
            if(allow_any){
                if(auto it=seeded.find(formal.name);it!=seeded.end()){
                    auto fixed=seeded;
                    require(typed_list_shape_match(concrete,it->second,fixed,depth+1)&&fixed==seeded,
                            "E_TYPE","typed list witness contradicts checked binding");return;
                }
            }
            exact(formal.name,concrete);return;
        }
        if(allow_any&&formal.kind==T::Any)return;
        if(formal.kind==T::Map||formal.kind==T::Sum)allow_any=false;
        require(type_head(concrete)==type_head(formal)&&concrete.items.size()==formal.items.size(),
                "E_TYPE","complete generic witness shape mismatch");
        for(size_t i=0;i<concrete.items.size();++i)exact_shape(concrete.items[i],formal.items[i],depth+1,allow_any);
    }
    void collect(const Value& v,const TypeSpec& t,size_t depth,bool persistent=true){
        work.visit(depth);
        if(t.kind==T::Variable){
            if(seeded.contains(t.name))return;
            if(v.kind()==K::Sum){require_closed_type(v.sum_type());exact(t.name,v.sum_type());}
            else if(v.kind()==K::Map){require_closed_type(v.map_type());exact(t.name,v.map_type());}
            else if(v.kind()==K::List&&v.list_type_witness()){require_closed_type(*v.list_type_witness());exact(t.name,*v.list_type_witness());}
            else{SeenRefs seen;positive(t.name,infer_partial_value(v,heap,seen,work,depth+1));}
            return;
        }
        switch(t.kind){
        case T::List:
            require(v.kind()==K::List,"E_TYPE","generic list argument shape mismatch");
            if(auto* witness=v.list_type_witness()){exact_shape(*witness,t,depth+1,true);break;}
            for(auto& x:v.as_list())collect(x,t.items.at(0),depth+1,persistent);
            break;
        case T::Record:
            require(v.kind()==K::Record&&v.as_record().size()==t.keys.size(),
                    "E_TYPE","generic record argument shape mismatch");
            for(size_t i=0;i<t.keys.size();++i){
                auto item=v.as_record().find_value(t.keys[i]);
                require(item!=nullptr,"E_TYPE","generic record field missing");
                collect(*item,t.items.at(i),depth+1,persistent);
            }break;
        case T::Sum:
            require(v.kind()==K::Sum,"E_TYPE","generic sum argument shape mismatch");
            require_closed_type(v.sum_type());
            exact_shape(v.sum_type(),t,depth+1);break;
        case T::Map:
            require(v.kind()==K::Map,"E_TYPE","generic map argument shape mismatch");
            require_closed_type(v.map_type());
            exact_shape(v.map_type(),t,depth+1);break;
        case T::Cell:{
            require(v.kind()==K::Ref&&heap.kind(v.as_ref())=="cell","E_TYPE","generic cell argument shape mismatch");
            auto child=heap.get(v.as_ref());
            collect(child,t.items.at(0),depth+1,false);break;
        }
        case T::Closure:
            // Closure constraints may need complete types from other
            // actual values to solve a captured/remaining parameter. Defer
            // without opportunistically binding outer variables.
            require(closures.size()+nested_closures.size()<4096,"E_RESOURCE","generic deferred closure evidence limit");
            if(persistent)closures.emplace_back(&v,&t);
            else nested_closures.emplace_back(v,&t);
            break;
        default:break; // Actual scalar/opaque validation below.
        }
    }
    TypeBindings solution(bool final)const{
        TypeBindings out=seeded;
        for(auto& [k,c]:constraints){
            if(c.exact){remember_type(out,k,*c.exact);continue;}
            if(has_conflict(c.partial)){
                if(final)fail("E_TYPE","incompatible generic argument type constraints");
                continue;
            }
            if(auto solved=finish_partial(c.partial))remember_type(out,k,*solved);
        }
        return out;
    }
};
// A complete known solution is never mutated by final argument checking.
// An unresolved variable may match a parameter whose constraints have
// already been collected (e.g. old parametric empty list len); returns
// cannot introduce a new binding from a conflicting value.
bool verify_resolved(const Value& v,const TypeSpec& t,const TypeBindings& solved,
                     const Heap& heap,size_t depth,bool admission){
    require(depth<=160,"E_RESOURCE","bound type validation depth limit");
    if(t.kind==T::Variable){
        auto it=solved.find(t.name);
        if(it==solved.end())return admission;
        return verify_resolved(v,it->second,solved,heap,depth+1,false);
    }
    switch(t.kind){
    case T::List:
        if(v.kind()!=K::List)return false;
        if(auto* witness=v.list_type_witness()){
            TypeBindings trial=solved;
            if(!typed_list_shape_match(*witness,t,trial,depth+1)||trial!=solved)return false;
        }
        for(auto& x:v.as_list())if(!verify_resolved(x,t.items.at(0),solved,heap,depth+1,admission))return false;
        return true;
    case T::Record:
        if(v.kind()!=K::Record||v.as_record().size()!=t.keys.size())return false;
        for(size_t i=0;i<t.keys.size();++i){
            auto item=v.as_record().find_value(t.keys[i]);
            if(!item||!verify_resolved(*item,t.items.at(i),solved,heap,depth+1,admission))return false;
        }return true;
    case T::Cell:
        return v.kind()==K::Ref&&heap.kind(v.as_ref())=="cell"&&
               verify_resolved(heap.get(v.as_ref()),t.items.at(0),solved,heap,depth+1,admission);
    default:{
        TypeBindings fixed=solved;
        return matches(v,t,fixed,heap,depth+1)&&fixed==solved;
    }
    }
}
bool contains_quantifier(const TypeSpec& t){
    if(t.kind==T::Quantified||!t.quantified.empty())return true;
    return std::any_of(t.items.begin(),t.items.end(),[](const auto& c){return contains_quantifier(c);});
}
bool concrete_positive(const TypeSpec& t){
    // Any in an actually declared complete closure signature is explicit
    // dynamic-domain evidence. Partial erased values never generate it.
    return !has_free_variable(t)&&!contains_quantifier(t);
}
TypeBindings solve_impl(std::span<const std::pair<const Value*,const TypeSpec*>> actual_formal,
                        const Heap& heap,TypeBindings seeded,size_t depth){
    require(depth<=160&&actual_formal.size()<=1024,"E_RESOURCE","generic activation evidence size/depth limit");
    TypeMeter m;
    for(auto& [k,t]:seeded){
        require(concrete_positive(t),"E_TYPE","unresolved checked activation type seed");
        m.add(0,8+k.size(),depth);measure_type(t,m,depth);
    }
    InferenceWork local_work;
    static thread_local InferenceWork* active_work=nullptr;
    struct Restore {InferenceWork*& slot;InferenceWork* prior;~Restore(){slot=prior;}};
    Restore restore{active_work,active_work};
    if(!active_work)active_work=&local_work;
    auto& work=*active_work;
    work.visit(depth);
    GenericConstraints c{{},seeded,work,heap,{},{}};
    for(auto [v,t]:actual_formal){
        require(v&&t,"E_RUNTIME","invalid generic activation evidence argument");
        c.collect(*v,*t,depth+1);
    }
    // All non-closure evidence is collected first. For each bounded fixed
    // point round, closure matching sees the SAME immutable solution,
    // and only positive complete newly inferred terms are accumulated.
    // Never accept a candidate because a preceding port happened to bind
    // an erased Any. Final verification uses exact argument values.
    size_t rounds=0;
    for(;;){
        auto base=c.solution(false);
        bool changed=false;
        auto trial_one=[&](const Value& v,const TypeSpec& t){
            work.visit(depth+1);
            TypeBindings trial=base;
            if(!matches(v,t,trial,heap,depth+1))return;
            for(auto& [k,p]:trial)if(!base.contains(k)&&concrete_positive(p)){
                bool existed=c.constraints.contains(k)&&c.constraints.at(k).exact.has_value();
                c.exact(k,p);changed|=!existed;
            }
        };
        for(auto [v,t]:c.closures)trial_one(*v,*t);
        for(auto& [v,t]:c.nested_closures)trial_one(v,*t);
        if(!changed)break;
        require(++rounds<=1024,"E_RESOURCE","generic closure constraint fixed point limit");
    }
    auto result=c.solution(true);
    for(auto [v,t]:actual_formal)
        require(verify_resolved(*v,*t,result,heap,depth+1,true),"E_TYPE","generic activation argument contradicts solved type");
    return result;
}
}

ValueSize measure_value(const Value& v){ Memo memo;return measure(v,memo,0); }
Value Value::list_from_tree(detail::PersistentList values,std::shared_ptr<const TypeSpec> witness){
    if(witness&&witness->kind!=TypeSpec::Kind::List)
        throw std::runtime_error("E_TYPE: expected complete list witness");
    return Value(ListPtr(new detail::ListStorage(std::move(values),std::move(witness)),
                         [](detail::ListStorage* p) noexcept { detail::release_container(p); }));
}
Value Value::list(List values,std::shared_ptr<const TypeSpec> witness){
    Memo memo;detail::PersistentList tree(std::move(values),[&](const Value& v){return measure(v,memo,0);});
    return list_from_tree(std::move(tree),std::move(witness));
}
Value Value::list_put(size_t index,Value value) const{
    return list_from_tree(as_list().set(index,value,measure_value(value)),list_type_handle());
}
Value Value::list_append(Value value) const{
    return list_from_tree(as_list().append(value,measure_value(value)),list_type_handle());
}
Value Value::list_remove(size_t index) const{
    return list_from_tree(as_list().remove(index),list_type_handle());
}
Value Value::list_slice(size_t lo,size_t hi) const{
    if(lo==0&&hi==as_list().size())return *this;
    return list_from_tree(as_list().slice(lo,hi),list_type_handle());
}
Value Value::list_with_witness(std::shared_ptr<const TypeSpec> witness) const{
    if(list_type_witness()&&(!witness||*list_type_witness()!=*witness))
        throw std::runtime_error("E_TYPE: cannot replace complete list witness");
    if(list_type_witness())return *this;
    return list_from_tree(as_list(),std::move(witness));
}
Value Value::record_from_tree(detail::PersistentMap values){
    return Value(RecordPtr(new detail::RecordStorage(std::move(values)),
                        [](detail::RecordStorage* p) noexcept { detail::release_container(p); }));
}
Value Value::record(Record values){
    Memo memo;detail::PersistentMap tree(std::move(values),[&](const std::string& k,const Value& v){
        unicode_length(k); return measure(v,memo,0);
    });
    return record_from_tree(std::move(tree));
}
Value Value::record_put(std::string key,Value value) const{
    unicode_length(key);return record_from_tree(as_record().set(key,value,measure_value(value)));
}
Value Value::record_drop(const std::string& key) const{
    if(!as_record().contains(key))return *this;
    return record_from_tree(as_record().drop(key));
}
Value Value::map(Record values,std::shared_ptr<const TypeSpec> witness){
    if(!witness||witness->kind!=TypeSpec::Kind::Map)
        throw std::runtime_error("E_TYPE: expected complete homogeneous map witness");
    detail::PersistentMap tree(std::move(values),[](const std::string& k,const Value& v){
        unicode_length(k);return measure_value(v);
    });
    return Value(MapPtr{std::shared_ptr<const detail::MapStorage>(new detail::MapStorage(std::move(tree),std::move(witness)),
        [](detail::MapStorage* p) noexcept { detail::release_container(p); })});
}
Value Value::map_put(std::string key,Value value) const{
    unicode_length(key);
    auto tree=as_map().set(key,value,measure_value(value));
    return Value(MapPtr{std::shared_ptr<const detail::MapStorage>(new detail::MapStorage(std::move(tree),map_type_handle()),
        [](detail::MapStorage* p) noexcept { detail::release_container(p); })});
}
Value Value::map_drop(const std::string& key) const{
    if(!as_map().contains(key))return *this;
    auto tree=as_map().drop(key);
    return Value(MapPtr{std::shared_ptr<const detail::MapStorage>(new detail::MapStorage(std::move(tree),map_type_handle()),
        [](detail::MapStorage* p) noexcept { detail::release_container(p); })});
}
void validate_value(const Value& v){(void)measure_value(v);}
// Host arguments/responses may contain session handles. Validate identity
// even when their declared type is "any"; JSON itself cannot create a Ref.
void validate_boundary_value(const Value& value,const Heap& heap){
    validate_value(value);
    std::vector<const Value*> pending{&value};
    std::unordered_set<const void*> seen;
    while(!pending.empty()){
        const auto* v=pending.back();pending.pop_back();
        if(v->kind()==K::Ref){
            require(heap.alive(v->as_ref()),"E_HEAP","foreign or reclaimed reference");
        }else if(v->kind()==K::List||v->kind()==K::Record||v->kind()==K::Sum||v->kind()==K::Map){
            if(!seen.insert(v->container_identity()).second)continue;
            if(v->kind()==K::Sum){
                TypeBindings vars;
                require(matches(*v,v->sum_type(),vars,heap,0),"E_TYPE","sum case or payload does not match its complete witness");
                pending.push_back(&v->sum_payload());
            }else if(v->kind()==K::List){
                if(auto* witness=v->list_type_witness()){TypeBindings vars;require(matches(*v,*witness,vars,heap,0),"E_TYPE","list payload contradicts type witness");}
                for(auto& x:v->as_list())pending.push_back(&x);
            }else if(v->kind()==K::Map){
                TypeBindings vars;require(matches(*v,v->map_type(),vars,heap,0),"E_TYPE","map payload contradicts type witness");
                for(auto& [_,x]:v->as_map())pending.push_back(&x);
            }else {for(auto& [_,x]:v->as_record())pending.push_back(&x);}
        }
    }
}
Value from_json(const Json& j){size_t n=0,b=0;return from_json_impl(j,0,n,b);}
Json to_json(const Value& v){validate_value(v);return to_json_impl(v,false);}
Json inspect_value(const Value& v){validate_value(v);return to_json_impl(v,true);}
bool truth(const Value& v){require(v.kind()==K::Bool,"E_TYPE","expected bool");return v.as_bool();}


// One exact mathematical integer semantics for the old optimized I64
// carrier and explicit fixed-width values. All mixed widths/signedness
// require an explicit checked or wrapping cast.
namespace {
IntType kind_of(FixedInt x){return {x.width,x.is_signed};}
FixedInt exact_integer(const Value& v){
    require(v.kind()==K::I64||v.kind()==K::FixedInt,"E_TYPE","expected exact integer");
    auto x=v.as_fixed_int();require(executable_int(kind_of(x)),"E_UNSUPPORTED","integer width not executable");return x;
}
__int128 math_value(FixedInt x){
    if(!x.is_signed)return __int128(x.bits);
    if(x.width==64)return __int128(std::bit_cast<int64_t>(x.bits));
    const uint64_t sign=uint64_t(1)<<(x.width-1);
    return (x.bits&sign)?__int128(x.bits)-(__int128(1)<<x.width):__int128(x.bits);
}
uint64_t bit_mask(uint8_t width){return integer_bits_mask(width);}
const char* overflow_message(IntType t){
    switch(t.bits){
    case 8:return t.is_signed?"signed i8 overflow":"unsigned u8 overflow";
    case 16:return t.is_signed?"signed i16 overflow":"unsigned u16 overflow";
    case 32:return t.is_signed?"signed i32 overflow":"unsigned u32 overflow";
    case 64:return t.is_signed?"signed i64 overflow":"unsigned u64 overflow";
    default:return "invalid integer width overflow";
    }
}
Value narrow_integer(__int128 v,IntType t,bool wrap){
    require(executable_int(t),"E_UNSUPPORTED","integer target not executable");
    __int128 lo=t.is_signed?-(__int128(1)<<(t.bits-1)):__int128(0);
    __int128 hi=t.is_signed?((__int128(1)<<(t.bits-1))-1):((__int128(1)<<t.bits)-1);
    if(!wrap&&!(v>=lo&&v<=hi))domain_fail(FailureDomain::NumericRange,"E_OVERFLOW",overflow_message(t));
    return Value::fixed_int(uint64_t(v)&bit_mask(t.bits),t.bits,t.is_signed);
}
std::pair<FixedInt,FixedInt> exact_pair(const Value& l,const Value& r){
    auto a=exact_integer(l),b=exact_integer(r);
    require(kind_of(a)==kind_of(b),"E_TYPE","integer operands must have exact same width and signedness");
    return {a,b};
}
}
Value integer_binary(std::string_view op,const Value& l,const Value& r,bool wrap){
    auto [a,b]=exact_pair(l,r);
    // The full unsigned64 product needs the full *unsigned* 128-bit
    // range. Signed __int128 would have host UB on (2^64-1)^2.
    // Use the same mathematical rule for every unsigned width.
    if(!a.is_signed){
        using Wide=unsigned __int128;
        const Wide x=a.bits,y=b.bits;Wide result=0;
        if(op=="add")result=x+y;
        else if(op=="sub"){
            if(!wrap&&x<y)domain_fail(FailureDomain::NumericRange,"E_OVERFLOW",overflow_message(kind_of(a)));
            result=x-y; // modulo 2^128, then low-width projection
        }else if(op=="mul")result=x*y;
        else if(op=="div"||op=="mod"){
            domain_require(y!=0,FailureDomain::Arithmetic,"E_DIV_ZERO","division by zero");
            result=op=="div"?x/y:x%y;
        }else fail("E_RUNTIME","unknown integer binary operator");
        const uint64_t mask=bit_mask(a.width);
        if(!wrap&&result>Wide(mask))domain_fail(FailureDomain::NumericRange,"E_OVERFLOW",overflow_message(kind_of(a)));
        return Value::fixed_int(uint64_t(result)&mask,a.width,false);
    }
    auto x=math_value(a),y=math_value(b);__int128 result=0;
    if(op=="add")result=x+y;
    else if(op=="sub")result=x-y;
    else if(op=="mul")result=x*y;
    else if(op=="div"||op=="mod"){
        domain_require(y!=0,FailureDomain::Arithmetic,"E_DIV_ZERO","division by zero");
        auto q=x/y;result=op=="div"?q:x-q*y;
    }else fail("E_RUNTIME","unknown integer binary operator");
    return narrow_integer(result,kind_of(a),wrap);
}
Value integer_compare(std::string_view op,const Value& l,const Value& r){
    auto [a,b]=exact_pair(l,r);auto x=math_value(a),y=math_value(b);
    if(op=="eq")return Value::boolean(x==y);
    if(op=="ne")return Value::boolean(x!=y);
    if(op=="lt")return Value::boolean(x<y);
    if(op=="le")return Value::boolean(x<=y);
    if(op=="gt")return Value::boolean(x>y);
    if(op=="ge")return Value::boolean(x>=y);
    fail("E_RUNTIME","unknown integer compare");
}
Value integer_bit_binary(std::string_view op,const Value& l,const Value& r){
    auto [a,b]=exact_pair(l,r);uint64_t v=0;
    if(op=="and")v=a.bits&b.bits;else if(op=="or")v=a.bits|b.bits;else if(op=="xor")v=a.bits^b.bits;
    else fail("E_RUNTIME","unknown integer bit operator");
    return Value::fixed_int(v,a.width,a.is_signed);
}
Value integer_bit_not(const Value& v){
    auto x=exact_integer(v);return Value::fixed_int((~x.bits)&bit_mask(x.width),x.width,x.is_signed);
}
Value integer_shift(std::string_view op,const Value& v,const Value& count){
    auto x=exact_integer(v),n=exact_integer(count);
    require(kind_of(n)==Int32U,"E_TYPE","shift count must be u32");
    require(n.bits<x.width,"E_BOUNDS","shift count outside integer width");
    uint64_t b=x.bits;unsigned k=unsigned(n.bits);
    if(op=="shl")b=(b<<k)&bit_mask(x.width);
    else if(op=="lshr")b>>=k;
    else if(op=="ashr"){
        require(x.is_signed,"E_TYPE","arithmetic shift requires signed integer");
        b>>=k;
        if(k&&((x.bits>>(x.width-1))&1))b|=bit_mask(x.width)^bit_mask(uint8_t(x.width-k));
    }else fail("E_RUNTIME","unknown shift operator");
    return Value::fixed_int(b,x.width,x.is_signed);
}
Value integer_cast(const Value& v,const Json& target,bool wrap){
    auto x=exact_integer(v);auto t=integer_type(target);require(t&&executable_int(*t),"E_TYPE","invalid executable integer cast target");
    return narrow_integer(math_value(x),*t,wrap);
}
Value fixed_int_literal(const Json& literal){
    require(literal.is_object()&&literal.as_object().size()==2&&literal.contains("type")&&literal.contains("bits_hex"),
            "E_TYPE","invalid exact integer literal");
    auto t=integer_type(literal.at("type"));require(t&&executable_int(*t)&&valid_hex_bits(literal.at("bits_hex"),*t),"E_TYPE","invalid integer literal bits/type");
    auto& s=literal.at("bits_hex").as_text();uint64_t bits=0;
    auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),bits,16);
    require(ec==std::errc{}&&end==s.data()+s.size(),"E_TYPE","invalid integer literal bits");
    return Value::fixed_int(bits,t->bits,t->is_signed);
}
Json inspect_integer(const Value& v){
    auto x=exact_integer(v);static constexpr char hex[]="0123456789abcdef";
    std::string bits(x.width/4,'0');uint64_t n=x.bits;
    for(size_t i=bits.size();i>0;--i){bits[i-1]=hex[n&15];n>>=4;}
    return Json::Object{{"type",canonical_integer_json(kind_of(x))},{"bits_hex",std::move(bits)}};
}
Value apply_integer_instruction(const Instruction& i,const std::vector<Value>& args){
    require(!args.empty(),"E_RUNTIME","integer operation missing operands");
    auto expected=integer_type(i.checked_operand_type);
    require(expected&&executable_int(*expected),"E_TYPE","typed integer instruction missing checked operand type");
    auto actual=exact_integer(args[0]);
    require(kind_of(actual)==*expected,"E_TYPE","typed operand does not match checked instruction width/signedness");
    switch(i.op){
    case Op::IntBinary:arity(args,2);require(i.a==0||i.a==1,"E_RUNTIME","invalid overflow policy");return integer_binary(i.text,args[0],args[1],i.a==1);
    case Op::IntCompare:arity(args,2);return integer_compare(i.text,args[0],args[1]);
    case Op::BitBinary:arity(args,2);return integer_bit_binary(i.text,args[0],args[1]);
    case Op::BitUnary:arity(args,1);require(i.text=="not","E_RUNTIME","invalid bit unary");return integer_bit_not(args[0]);
    case Op::Shift:arity(args,2);return integer_shift(i.text,args[0],args[1]);
    case Op::CastInt:arity(args,1);require(i.a==0||i.a==1,"E_RUNTIME","invalid cast policy");return integer_cast(args[0],i.literal,i.a==1);
    default:break;
    }
    fail("E_RUNTIME","unknown typed integer operation");
}

namespace {
using TypeHandle=std::shared_ptr<const TypeSpec>;
TypeHandle child_handle(const TypeHandle& parent,size_t index){
    return TypeHandle(parent,&parent->items.at(index));
}
// A legacy structural List<Any> (including nested ordinary Record/List
// holes) is not positive evidence for that exact element type. Do not
// replace the old inference from its actual data with a new Any witness.
// Closed Sum/Map witnesses are invariant; Any within one is explicitly
// part of the complete type identity, never a structural inference hole.
bool positive_list_witness(const TypeSpec& t){
    if(t.kind==T::Any)return false;
    if(t.kind==T::Map||t.kind==T::Sum)return true;
    return std::all_of(t.items.begin(),t.items.end(),[](const TypeSpec& x){
        return positive_list_witness(x);
    });
}
bool attachment_changed(const Value& old,const Value& value){
    // Structural equality intentionally ignores old list witness metadata.
    // Detect an actual storage change rather than comparing just values.
    return old.kind()!=value.kind()||old.container_identity()!=value.container_identity();
}
Value attach_impl(const Value& v,const TypeHandle& expected,const Heap& heap,size_t depth,ValueSize& projected){
    require(depth<=160,"E_RESOURCE","typed collection attachment depth limit");
    const auto& t=*expected;
    if(t.kind==T::Any)return v;
    if(t.kind==T::List){
        // Already typed values keep their original complete witness,
        // including when viewed through an explicit List<Any>.
        auto witness=v.list_type_handle();
        const bool attach=!witness&&positive_list_witness(t);
        if(attach)witness=expected;
        const auto child=child_handle(witness?witness:expected,0);
        Value result=v;
        if(attach){
            const auto extra=complete_witness_size(*expected);
            projected.nodes+=extra.nodes;projected.bytes+=extra.bytes;bounded(projected);
            result=v.list_with_witness(witness);
        }
        size_t i=0;
        for(const auto& old:v.as_list()){
            auto x=attach_impl(old,child,heap,depth+1,projected);
            if(attachment_changed(old,x))result=result.list_put(i,std::move(x));
            ++i;
        }
        return result;
    }
    if(t.kind==T::Record){
        Value result=v;
        for(size_t i=0;i<t.keys.size();++i){
            const auto& old=v.as_record().at(t.keys[i]);
            auto x=attach_impl(old,child_handle(expected,i),heap,depth+1,projected);
            if(attachment_changed(old,x))result=result.record_put(t.keys[i],std::move(x));
        }
        return result;
    }
    if(t.kind==T::Sum){
        const auto selected=case_index(v.sum_type(),v.sum_case());
        auto x=attach_impl(v.sum_payload(),child_handle(expected,selected),heap,depth+1,projected);
        if(attachment_changed(v.sum_payload(),x))return Value::sum(expected,v.sum_case(),std::move(x));
        return v;
    }
    if(t.kind==T::Map){
        // Existing Map already has the exact complete witness. Preserve
        // it and attach nested values only if a trusted constructor
        // supplied a compatible but not-yet-witnessed child.
        auto witness=v.map_type_handle(),child=child_handle(witness,0);
        Value result=v;
        for(auto& [k,old]:v.as_map()){
            auto x=attach_impl(old,child,heap,depth+1,projected);
            if(attachment_changed(old,x))result=result.map_put(k,std::move(x));
        }
        return result;
    }
    // No implicit Record -> Map conversion or heap alias write.
    return v;
}
TypeHandle complete_handle(const TypeSpec& t){
    TypeMeter m;measure_type(t,m);require_closed_type(t);
    return std::make_shared<const TypeSpec>(t);
}
Value admit_with_handle(const Value& v,const TypeHandle& t,const Heap& heap){
    validate_boundary_value(v,heap);TypeBindings vars;
    require(matches(v,*t,vars,heap,0)&&vars.empty(),"E_TYPE","value does not match complete typed collection witness");
    auto projected=measure_value(v);
    auto result=attach_impl(v,t,heap,0,projected);
    validate_value(result);return result;
}
}
Value attach_type_witness(const Value& v,const TypeSpec& t,const Heap& heap){
    return admit_with_handle(v,complete_handle(t),heap);
}
Value make_map_value(const TypeSpec& t,Value::Record values,const Heap& heap){
    require(t.kind==T::Map,"E_TYPE","expected homogeneous map type");
    auto witness=complete_handle(t),child=child_handle(witness,0);
    ValueSize total=complete_witness_size(t);++total.nodes;total.bytes+=8;bounded(total);
    for(auto& [k,x]:values){
        unicode_length(k);const auto raw=measure_value(x);
        bounded({total.nodes+raw.nodes,total.bytes+k.size()+8+raw.bytes,std::max(total.depth,raw.depth+1)});
        x=admit_with_handle(x,child,heap);const auto actual=measure_value(x);
        total.nodes+=actual.nodes;total.bytes+=k.size()+8+actual.bytes;total.depth=std::max(total.depth,actual.depth+1);bounded(total);
    }
    auto result=Value::map(std::move(values),std::move(witness));validate_boundary_value(result,heap);return result;
}
Value make_list_value(const TypeSpec& t,Value::List values,const Heap& heap){
    require(t.kind==T::List,"E_TYPE","expected list type");
    auto witness=complete_handle(t),child=child_handle(witness,0);
    const bool attach=positive_list_witness(t);
    ValueSize total=attach?complete_witness_size(t):ValueSize{};++total.nodes;total.bytes+=8;bounded(total);
    for(auto& x:values){
        const auto raw=measure_value(x);bounded({total.nodes+raw.nodes,total.bytes+raw.bytes,std::max(total.depth,raw.depth+1)});
        x=admit_with_handle(x,child,heap);const auto actual=measure_value(x);
        total.nodes+=actual.nodes;total.bytes+=actual.bytes;total.depth=std::max(total.depth,actual.depth+1);bounded(total);
    }
    auto result=Value::list(std::move(values),attach?std::move(witness):TypeHandle{});validate_boundary_value(result,heap);return result;
}

Value apply_primitive(Prim op,const std::vector<Value>& a,Heap& heap,uint64_t context) {
    switch(op){
    case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:
    case Prim::Lt:case Prim::Le:case Prim::Gt:case Prim::Ge:
        arity(a,2);return checked_binary(op,a[0],a[1]);
    case Prim::Eq:case Prim::Ne:{
        arity(a,2);bool same=a[0]==a[1];return boolean(op==Prim::Eq?same:!same);
    }
    case Prim::And:arity(a,2);return boolean(truth(a[0])&&truth(a[1]));
    case Prim::Or:arity(a,2);return boolean(truth(a[0])||truth(a[1]));
    case Prim::Not:arity(a,1);return boolean(!truth(a[0]));
    case Prim::Select:arity(a,3);return truth(a[0])?a[1]:a[2];
    case Prim::IsList:arity(a,1);return boolean(is_kind(a[0],K::List));
    case Prim::IsRecord:arity(a,1);return boolean(is_kind(a[0],K::Record));
    case Prim::Len:
        arity(a,1);
        if(a[0].kind()==K::List)return Value::i64(checked_narrow(a[0].as_list().size()));
        if(keyed(a[0]))return Value::i64(checked_narrow(keyed_size(a[0])));
        if(a[0].kind()==K::Text)return Value::i64(checked_narrow(unicode_length(a[0].as_text())));
        fail("E_TYPE","len expects collection/text");
    case Prim::Get:{
        arity(a,2);
        if(keyed(a[0])) {
            const bool map=a[0].kind()==K::Map;
            require(a[1].kind()==K::Text,map?"E_TYPE":"E_BOUNDS",map?"expected text map key":"missing record field");
            const auto* value=keyed_find(a[0],a[1].as_text());
            domain_require(value!=nullptr,FailureDomain::Bounds,"E_BOUNDS",map?"missing map key":"missing record field");
            return *value;
        }
        require(a[0].kind()==K::List&&a[1].kind()==K::I64,"E_BOUNDS","invalid collection index");
        auto i=a[1].as_i64();
        domain_require(i>=0&&uint64_t(i)<a[0].as_list().size(),FailureDomain::Bounds,"E_BOUNDS","invalid collection index");
        return a[0].as_list()[size_t(i)];
    }
    case Prim::Append:{
        arity(a,2);require(a[0].kind()==K::List,"E_TYPE","append expects list");
        auto witness=a[0].list_type_handle();
        auto item=witness?admit_with_handle(a[1],child_handle(witness,0),heap):a[1];
        auto x=measure_value(a[0]),y=measure_value(item);
        bounded({x.nodes+y.nodes,x.bytes+y.bytes,std::max(x.depth,y.depth+1)});
        return a[0].list_append(std::move(item));
    }
    case Prim::Remove:{
        arity(a,2);require(a[0].kind()==K::List&&a[1].kind()==K::I64,
                           "E_BOUNDS","invalid remove index");
        auto i=a[1].as_i64();
        domain_require(i>=0&&uint64_t(i)<a[0].as_list().size(),FailureDomain::Bounds,"E_BOUNDS","invalid remove index");
        return a[0].list_remove(size_t(i));
    }
    case Prim::Concat:{
        arity(a,2);auto& x=text(a[0]);auto& y=text(a[1]);
        require(x.size()<=MAX_VALUE_BYTES-8 && y.size()<=MAX_VALUE_BYTES-8-x.size(),
                "E_RESOURCE","text expansion would exceed value limit");
        return Value::text(x+y);
    }
    case Prim::Keys:{
        arity(a,1);require(keyed(a[0]),"E_TYPE","keys expects record/map");
        const auto n=keyed_size(a[0]);
        ValueSize size{1,8,n?size_t(1):size_t(0)};
        Value::List result;result.reserve(n);
        auto enumerate=[&](const auto& entries){
            for(auto& [k,_]:entries){unicode_length(k);++size.nodes;size.bytes+=k.size()+8;bounded(size);}
            for(auto& [k,_]:entries)result.push_back(Value::text(k));
        };
        if(a[0].kind()==K::Map)enumerate(a[0].as_map());else enumerate(a[0].as_record());
        if(a[0].kind()==K::Map){TypeSpec t=scalar(T::List);t.items.push_back(scalar(T::Text));return make_list_value(t,std::move(result),heap);}
        return Value::list(std::move(result));
    }
    case Prim::Has:{
        arity(a,2);require(keyed(a[0])&&a[1].kind()==K::Text,"E_TYPE","has expects record/map and text key");
        return boolean(keyed_find(a[0],a[1].as_text())!=nullptr);
    }
    case Prim::Put:{
        arity(a,3);
        const auto old=measure_value(a[0]);
        if(keyed(a[0])){
            auto& k=text(a[1]);unicode_length(k);
            const bool map=a[0].kind()==K::Map;
            auto witness=map?a[0].map_type_handle():TypeHandle{};
            auto value=witness?admit_with_handle(a[2],child_handle(witness,0),heap):a[2];
            auto replacement=measure_value(value);const auto* prior=keyed_find(a[0],k);
            ValueSize removed{};size_t key_bytes=0;
            if(prior)removed=measure_value(*prior);
            else key_bytes=k.size()+8;
            bounded({old.nodes-removed.nodes+replacement.nodes,
                     old.bytes-removed.bytes+replacement.bytes+key_bytes,
                     std::max(old.depth,replacement.depth+1)});
            if(map)return a[0].map_put(k,std::move(value));
            return a[0].record_put(k,std::move(value));
        }
        require(a[0].kind()==K::List&&a[1].kind()==K::I64,"E_TYPE","put expects record/map text or list/i64");
        auto i=a[1].as_i64();
        domain_require(i>=0&&uint64_t(i)<a[0].as_list().size(),FailureDomain::Bounds,"E_BOUNDS","invalid replacement index");
        auto witness=a[0].list_type_handle();
        auto value=witness?admit_with_handle(a[2],child_handle(witness,0),heap):a[2];
        auto replacement=measure_value(value);auto removed=measure_value(a[0].as_list()[size_t(i)]);
        bounded({old.nodes-removed.nodes+replacement.nodes,old.bytes-removed.bytes+replacement.bytes,
                 std::max(old.depth,replacement.depth+1)});
        return a[0].list_put(size_t(i),std::move(value));
    }
    case Prim::DropKey:{
        arity(a,2);require(keyed(a[0]),"E_TYPE","drop_key expects record/map");
        auto& k=text(a[1]);
        if(a[0].kind()==K::Map)return a[0].map_drop(k);
        return a[0].record_drop(k);
    }
    case Prim::IsI64:arity(a,1);return boolean(a[0].kind()==K::I64);
    case Prim::IsBool:arity(a,1);return boolean(a[0].kind()==K::Bool);
    case Prim::IsText:arity(a,1);return boolean(a[0].kind()==K::Text);
    case Prim::IsUnit:arity(a,1);return boolean(a[0].kind()==K::Unit);
    case Prim::IsRef:arity(a,1);return boolean(a[0].kind()==K::Ref);
    case Prim::Slice:{
        arity(a,3);
        if(a[0].kind()==K::List){
            auto& list=a[0].as_list();auto [lo,hi]=slice_bounds(list.size(),a[1],a[2]);
            if(lo==0&&hi==list.size())return a[0];
            return a[0].list_slice(lo,hi);
        }
        auto& s=text(a[0]);auto [lo,hi]=slice_bounds(unicode_length(s),a[1],a[2]);
        size_t start=s.size(),end=s.size(),cp=0;
        for(size_t i=0;i<s.size();++i){
            auto ch=static_cast<unsigned char>(s[i]);if((ch&0xc0)==0x80)continue;
            if(cp==lo)start=i;
            if(cp==hi){end=i;break;}++cp;
        }
        return Value::text(s.substr(start,end-start));
    }
    case Prim::I64Text:arity(a,1);return Value::text(std::to_string(checked_integer(a[0])));
    case Prim::TextI64:{
        arity(a,1);auto& s=text(a[0]);int64_t n=0;
        auto r=std::from_chars(s.data(),s.data()+s.size(),n,10);
        domain_require(r.ptr==s.data()+s.size()&&r.ec!=std::errc::invalid_argument,FailureDomain::InvalidInput,"E_TYPE","invalid decimal i64 text");
        domain_require(r.ec!=std::errc::result_out_of_range,FailureDomain::NumericRange,"E_OVERFLOW","decimal i64 outside range");
        domain_require(r.ec==std::errc{},FailureDomain::InvalidInput,"E_TYPE","invalid decimal i64 text");return Value::i64(n);
    }
    case Prim::TextBytes:{
        arity(a,1);auto& s=text(a[0]);unicode_length(s);
        require(s.size()+1<=MAX_VALUE_NODES&&s.size()<=MAX_VALUE_BYTES/8-1,"E_RESOURCE","byte list expansion limit");
        Value::List out;out.reserve(s.size());for(unsigned char c:s)out.push_back(Value::i64(c));
        return Value::list(std::move(out));
    }
    case Prim::BytesText:{
        arity(a,1);require(a[0].kind()==K::List,"E_TYPE","bytes_text expects byte list");
        auto& list=a[0].as_list();require(list.size()<=MAX_VALUE_BYTES-8,"E_RESOURCE","byte text limit");
        std::string out;out.reserve(list.size());
        for(auto& x:list){auto n=checked_integer(x);domain_require(n>=0&&n<=255,FailureDomain::Bounds,"E_BOUNDS","byte outside 0..255");out.push_back(char(n));}
        unicode_length(out,true);return Value::text(std::move(out));
    }
    case Prim::JsonText:{
        arity(a,1);validate_value(a[0]);size_t size=0;json_output_size(a[0],size);
        return Value::text(dump(to_json(a[0])));
    }
    case Prim::TextJson:arity(a,1);return from_json(parse(text(a[0])));
    case Prim::JoinText:{
        arity(a,2);require(a[0].kind()==K::List,"E_TYPE","join_text expects list of text");
        auto& items=a[0].as_list();auto& separator=text(a[1]);unicode_length(separator);
        size_t size=0;
        if(items.size()>1){
            require(separator.size()<=(MAX_VALUE_BYTES-8)/(items.size()-1),"E_RESOURCE","join separator expansion limit");
            size=separator.size()*(items.size()-1);
        }
        for(auto& x:items){
            auto& part=text(x);unicode_length(part);
            require(part.size()<=MAX_VALUE_BYTES-8-size,"E_RESOURCE","joined text expansion limit");size+=part.size();
        }
        std::string out;out.reserve(size);
        for(size_t i=0;i<items.size();++i){if(i)out+=separator;out+=items[i].as_text();}
        return Value::text(std::move(out));
    }
    case Prim::Alloc:arity(a,1);return Value::ref(heap.allocate("cell",a[0]));
    case Prim::Read:arity(a,1);return heap.get(cell_ref(a[0],heap));
    case Prim::Write:arity(a,2);heap.write(cell_ref(a[0],heap),a[1]);return boolean(true);
    case Prim::ContextId:arity(a,0);return Value::i64(checked_narrow(context));
    default:break;
    }
    fail("E_UNSUPPORTED","primitive requires scheduler or unsupported execution mode");
}

TypeSpec decode_type(const Json& type,const std::vector<std::string>& variables){
    if(type.is_text()){
        const auto& t=type.as_text();
        if(std::find(variables.begin(),variables.end(),t)!=variables.end()){
            auto v=scalar(T::Variable);v.name=t;return v;
        }
        if(t=="any")return scalar(T::Any);
        if(t=="unit")return scalar(T::Unit);
        if(t=="i64")return scalar(T::I64);
        if(t=="bool")return scalar(T::Bool);
        if(t=="text")return scalar(T::Text);
        if(t=="context")return scalar(T::Context);
        if(t=="group")return scalar(T::Group);
        if(t=="task")return scalar(T::Task);
    } else if(type.is_object()){
        if(auto f=float_type(type)){auto t=scalar(T::Float);t.int_bits=f->bits;return t;}
        if(auto k=integer_type(type)){
            require(executable_int(*k),"E_UNSUPPORTED","integer type not executable in this profile");
            if(*k==Int64S)return scalar(T::I64);
            auto t=scalar(T::FixedInt);t.int_bits=k->bits;t.int_signed=k->is_signed;return t;
        }
        if(canonical_bool(type))return scalar(T::Bool);
        if(type.contains("resource")){
            auto v=scalar(T::OpaqueRef);v.name="resource:"+type.at("resource").as_text();return v;
        }
        if(type.contains("map")){
            require(type.as_object().size()==1,"E_TYPE","invalid homogeneous map descriptor");
            auto v=scalar(T::Map);v.items.push_back(decode_type(type.at("map"),variables));return v;
        }
        if(type.contains("list")||type.contains("cell")){
            const bool is_list=type.contains("list");auto v=scalar(is_list?T::List:T::Cell);
            v.items.push_back(decode_type(type.at(is_list?"list":"cell"),variables));return v;
        }
        if(type.contains("record")||type.contains("sum")){
            const bool sum=type.contains("sum");
            if(sum)require(type.as_object().size()==1&&type.at("sum").is_object()&&!type.at("sum").as_object().empty(),
                           "E_TYPE","invalid finite sum descriptor");
            auto v=scalar(sum?T::Sum:T::Record);
            for(auto& [k,t]:type.at(sum?"sum":"record").as_object()){
                v.keys.push_back(k);v.items.push_back(decode_type(t,variables));
            }
            return v;
        }
        if(type.contains("closure")){
            auto v=scalar(T::Closure);auto& s=type.at("closure");
            if(s.contains("target"))v.name=s.at("target").as_text();
            auto scope=variables;
            if(s.contains("type_params"))for(auto& x:s.at("type_params").as_array()){
                v.quantified.push_back(x.as_text());scope.push_back(x.as_text());
            }
            for(auto& [k,t]:s.at("params").as_object()){
                v.keys.push_back(k);v.items.push_back(decode_type(t,scope));
            }
            v.items.push_back(decode_type(s.at("returns"),scope));return v;
        }
    }
    fail("E_TYPE","unsupported runtime type descriptor");
}
TypeSpec infer_type(const Value& v,const Heap* heap){return infer_value(v,heap);}
bool matches_type(const Value& v,const TypeSpec& t,TypeBindings& vars,const Heap& heap){
    return matches(v,t,vars,heap,0);
}
TypeBindings solve_type_bindings(
    std::span<const std::pair<const Value*,const TypeSpec*>> actual_formal,
    const Heap& heap,TypeBindings seeded){
    return solve_impl(actual_formal,heap,std::move(seeded),0);
}
std::optional<TypeSpec> resolve_type_witness(const TypeSpec& t,const TypeBindings& vars){
    TypeMeter m;measure_type(t,m);
    // Do not substitute an outer name into a separately bound type scope.
    if(contains_quantifier(t))return std::nullopt;
    auto out=expected_shape(t,vars,{});
    if(!concrete_positive(out))return std::nullopt;
    return out;
}
bool matches_bound_type(const Value& v,const TypeSpec& t,const TypeBindings& vars,const Heap& heap){
    return verify_resolved(v,t,vars,heap,0,false);
}
TypeSpec resolve_sum_type(const TypeSpec& t,const TypeBindings& variables){
    require_supported_sum_witness(t);
    auto concrete=expected_shape(t,variables,{});
    require(concrete.kind==T::Sum,"E_TYPE","expected finite sum type");
    require_closed_type(concrete);
    return concrete;
}
Value make_sum_value(const TypeSpec& t,std::string name,Value payload,const Heap& heap){
    TypeMeter m;measure_type(t,m);require_closed_type(t);
    const auto selected=case_index(t,name);
    validate_boundary_value(payload,heap);
    TypeBindings vars;
    require(matches(payload,t.items[selected],vars,heap,0),"E_TYPE","variant payload does not match selected stable case");
    auto result=Value::sum(std::make_shared<const TypeSpec>(t),std::move(name),std::move(payload));
    validate_value(result);return result;
}
Value wrap_exit(const Function& fn,int32_t reason,Value v){
    require(reason>=0&&size_t(reason)<fn.exits.size(),"E_END","invalid end port");
    require(!fn.typed_exits,"E_TARGET_UNSUPPORTED","typed exit must use the checked Sum return path");
    if(fn.exits.size()==1&&fn.exits.front()=="value")return v;
    auto out=Value::record({{"reason",Value::text(fn.exits[size_t(reason)])},{"value",std::move(v)}});
    validate_value(out);return out;
}
} // namespace bind
