#include "value_ops.hpp"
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
size_t unicode_length(const std::string& s) {
    require(s.size()<=MAX_VALUE_BYTES,"E_RESOURCE","text limit");
    size_t count=0;
    for(size_t i=0;i<s.size();++count) {
        const auto c=static_cast<unsigned char>(s[i++]);
        if(c<0x80) continue;
        unsigned n=0,cp=0,minimum=0;
        if(c>=0xc2 && c<=0xdf) { n=1;cp=c&0x1f;minimum=0x80; }
        else if(c>=0xe0 && c<=0xef) {n=2;cp=c&0x0f;minimum=0x800;}
        else if(c>=0xf0 && c<=0xf4) {n=3;cp=c&0x07;minimum=0x10000;}
        else fail("E_TYPE","invalid UTF-8 text");
        require(n<=s.size()-i,"E_TYPE","invalid UTF-8 text");
        for(unsigned j=0;j<n;++j) {
            auto b=static_cast<unsigned char>(s[i++]);
            require((b&0xc0)==0x80,"E_TYPE","invalid UTF-8 text");
            cp=(cp<<6)|(b&0x3f);
        }
        require(cp>=minimum && cp<=0x10ffff && !(cp>=0xd800&&cp<=0xdfff),
                "E_TYPE","invalid UTF-8 text");
    }
    return count;
}

using Memo=std::unordered_map<const void*,ValueSize>;
ValueSize measure(const Value& v,Memo& memo,size_t level) {
    require(level<=MAX_VALUE_DEPTH,"E_RESOURCE","value depth limit");
    switch(v.kind()) {
    case K::Unit:case K::Bool:case K::I64:case K::Ref:return {1,8,0};
    case K::Text: {
        const auto& s=v.as_text();
        unicode_length(s);
        ValueSize out{1,s.size()+8,0};bounded(out);return out;
    }
    case K::List:case K::Record:break;
    }
    const void* key=v.kind()==K::List?static_cast<const void*>(&v.as_list()):
                                     static_cast<const void*>(&v.as_record());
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
        require(v.as_list().size()<MAX_VALUE_NODES,"E_RESOURCE","list length limit");
        for(auto& x:v.as_list())child(x);
    } else {
        require(v.as_record().size()<MAX_VALUE_NODES,"E_RESOURCE","record length limit");
        for(auto& [k,x]:v.as_record()) {
            unicode_length(k);out.bytes+=k.size()+8;bounded(out);child(x);
        }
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
    require(lo>=0&&hi>=lo&&uint64_t(hi)<=length,"E_BOUNDS","invalid half-open slice");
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
    case K::List:{
        auto t=scalar(T::List);
        TypeSpec item;TypeMeter child;
        if (!v.as_list().empty()) {
            item=infer(v.as_list().front(),depth+1,heap,seen,child);
            for(size_t i=1;i<v.as_list().size();++i){
                TypeMeter other;
                if(infer(v.as_list()[i],depth+1,heap,seen,other)!=item){item=TypeSpec{};child={};break;}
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
    result.quantified=e.quantified;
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
                     TypeBindings& outer,size_t depth=0,bool from_binding=false){
    require(depth<=160,"E_RESOURCE","signature type depth limit");
    if(a.kind==T::Variable&&!from_binding){
        const auto it=actual.find(a.name);
        if(it!=actual.end())return signature_match(it->second,e,actual,outer,depth+1,true);
        // No concrete evidence exists if both sides are unbound generic
        // variables. Do not arbitrarily bind two unrelated scopes.
        if(has_free_variable(e))return false;
        remember_type(actual,a.name,e);return true;
    }
    if(e.kind==T::Variable){
        auto it=outer.find(e.name);
        if(it!=outer.end())return signature_match(a,it->second,actual,outer,depth+1,from_binding);
        if(a.kind==T::Variable||a.kind==T::Quantified||has_free_variable(a))return false;
        remember_type(outer,e.name,a);return true;
    }
    if(e.kind==T::Quantified||a.kind==T::Quantified)return a==e;
    if(a.kind==T::Any||e.kind==T::Any)return true;
    if(a.kind!=e.kind||a.keys!=e.keys||a.items.size()!=e.items.size())return false;
    if(a.kind==T::Closure){
        if(!e.name.empty()&&a.name!=e.name)return false;
        // Nested closure quantifiers introduce a fresh rank-1 binder; only
        // exact signatures are accepted at this deeper dynamic boundary.
        if(!a.quantified.empty()||!e.quantified.empty())return a==e;
    }
    if(a.kind==T::OpaqueRef&&!e.name.empty()&&a.name!=e.name)return false;
    for(size_t i=0;i<a.items.size();++i)
        if(!signature_match(a.items[i],e.items[i],actual,outer,depth+1,from_binding))return false;
    return true;
}
bool matches(const Value& v,const TypeSpec& t,TypeBindings& inferred,const Heap& heap,size_t depth) {
    require(depth<=160,"E_RESOURCE","runtime type nesting limit");
    switch(t.kind){
    case T::Any:return true;
    case T::Unit:return v.kind()==K::Unit;
    case T::Bool:return v.kind()==K::Bool;
    case T::Text:return v.kind()==K::Text;
    case T::I64:return v.kind()==K::I64;
    case T::Group:case T::Task:case T::Context:return v.kind()==K::I64 && v.as_i64()>0;
    case T::Variable:{
        auto it=inferred.find(t.name);
        if(it==inferred.end()){remember_type(inferred,t.name,infer_value(v,&heap,depth+1));return true;}
        return matches(v,it->second,inferred,heap,depth+1);
    }
    case T::List:
        if(v.kind()!=K::List)return false;
        for(auto& x:v.as_list())if(!matches(x,t.items.at(0),inferred,heap,depth+1))return false;
        return true;
    case T::Record:{
        if(v.kind()!=K::Record||v.as_record().size()!=t.keys.size())return false;
        for(size_t i=0;i<t.keys.size();++i){
            auto it=v.as_record().find(t.keys[i]);
            if(it==v.as_record().end()||!matches(it->second,t.items.at(i),inferred,heap,depth+1))return false;
        }
        return true;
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
        std::vector<TypeSpec> params;
        for(uint32_t i=0;i<fn.ports.size();++i){
            auto declared=decode_type(fn.param_types.at(i),fn.type_params);
            if(auto cap=cl.captures.find(i);cap!=cl.captures.end()){
                if(heap.kind(cap->second)!="binding"||
                   !matches(heap.get(cap->second),declared,actual,heap,depth+1))return false;
            }else{remaining.push_back(fn.ports[i]);params.push_back(std::move(declared));}
        }
        if(remaining!=t.keys||t.items.size()!=params.size()+1)return false;
        std::set<std::string> quantified(t.quantified.begin(),t.quantified.end());
        for(size_t i=0;i<params.size();++i){
            auto expect=expected_shape(t.items[i],inferred,quantified,depth+1);
            if(!signature_match(params[i],expect,actual,inferred,depth+1))return false;
        }
        auto returns=decode_type(fn.returns,fn.type_params);
        if(fn.exits!=std::vector<std::string>{"value"}){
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
}

ValueSize measure_value(const Value& v){ Memo memo;return measure(v,memo,0); }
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
        }else if(v->kind()==K::List||v->kind()==K::Record){
            if(!seen.insert(v->container_identity()).second)continue;
            if(v->kind()==K::List){for(auto& x:v->as_list())pending.push_back(&x);}
            else {for(auto& [_,x]:v->as_record())pending.push_back(&x);}
        }
    }
}
Value from_json(const Json& j){size_t n=0,b=0;return from_json_impl(j,0,n,b);}
Json to_json(const Value& v){validate_value(v);return to_json_impl(v,false);}
Json inspect_value(const Value& v){validate_value(v);return to_json_impl(v,true);}
bool truth(const Value& v){require(v.kind()==K::Bool,"E_TYPE","expected bool");return v.as_bool();}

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
        if(a[0].kind()==K::Record)return Value::i64(checked_narrow(a[0].as_record().size()));
        if(a[0].kind()==K::Text)return Value::i64(checked_narrow(unicode_length(a[0].as_text())));
        fail("E_TYPE","len expects collection/text");
    case Prim::Get:{
        arity(a,2);
        if(a[0].kind()==K::Record) {
            require(a[1].kind()==K::Text,"E_BOUNDS","missing record field");
            auto it=a[0].as_record().find(a[1].as_text());
            require(it!=a[0].as_record().end(),"E_BOUNDS","missing record field");
            return it->second;
        }
        require(a[0].kind()==K::List&&a[1].kind()==K::I64,"E_BOUNDS","invalid collection index");
        auto i=a[1].as_i64();
        require(i>=0&&uint64_t(i)<a[0].as_list().size(),"E_BOUNDS","invalid collection index");
        return a[0].as_list()[size_t(i)];
    }
    case Prim::Append:{
        arity(a,2);require(a[0].kind()==K::List,"E_TYPE","append expects list");
        auto x=measure_value(a[0]),y=measure_value(a[1]);
        bounded({x.nodes+y.nodes,x.bytes+y.bytes,std::max(x.depth,y.depth+1)});
        auto result=a[0].as_list();result.push_back(a[1]);return Value::list(std::move(result));
    }
    case Prim::Remove:{
        arity(a,2);require(a[0].kind()==K::List&&a[1].kind()==K::I64,
                           "E_BOUNDS","invalid remove index");
        auto i=a[1].as_i64();
        require(i>=0&&uint64_t(i)<a[0].as_list().size(),"E_BOUNDS","invalid remove index");
        auto result=a[0].as_list();result.erase(result.begin()+i);return Value::list(std::move(result));
    }
    case Prim::Concat:{
        arity(a,2);auto& x=text(a[0]);auto& y=text(a[1]);
        require(x.size()<=MAX_VALUE_BYTES-8 && y.size()<=MAX_VALUE_BYTES-8-x.size(),
                "E_RESOURCE","text expansion would exceed value limit");
        return Value::text(x+y);
    }
    case Prim::Keys:{
        arity(a,1);require(a[0].kind()==K::Record,"E_TYPE","keys expects record");
        const auto& record=a[0].as_record();
        ValueSize size{1,8,record.empty()?size_t(0):size_t(1)};
        for(auto& [k,_]:record){unicode_length(k);++size.nodes;size.bytes+=k.size()+8;bounded(size);}
        Value::List result;result.reserve(record.size());
        for(auto& [k,_]:record)result.push_back(Value::text(k));
        return Value::list(std::move(result));
    }
    case Prim::Has:{
        arity(a,2);require(a[0].kind()==K::Record&&a[1].kind()==K::Text,"E_TYPE","has expects record and text key");
        return boolean(a[0].as_record().contains(a[1].as_text()));
    }
    case Prim::Put:{
        arity(a,3);
        const auto old=measure_value(a[0]),replacement=measure_value(a[2]);
        if(a[0].kind()==K::Record){
            auto& k=text(a[1]);unicode_length(k);
            auto it=a[0].as_record().find(k);
            ValueSize removed{};size_t key_bytes=0;
            if(it!=a[0].as_record().end())removed=measure_value(it->second);
            else key_bytes=k.size()+8;
            bounded({old.nodes-removed.nodes+replacement.nodes,
                     old.bytes-removed.bytes+replacement.bytes+key_bytes,
                     std::max(old.depth,replacement.depth+1)});
            auto result=a[0].as_record();result.insert_or_assign(k,a[2]);
            return Value::record(std::move(result));
        }
        require(a[0].kind()==K::List&&a[1].kind()==K::I64,"E_TYPE","put expects record/text or list/i64");
        auto i=a[1].as_i64();
        require(i>=0&&uint64_t(i)<a[0].as_list().size(),"E_BOUNDS","invalid replacement index");
        auto removed=measure_value(a[0].as_list()[size_t(i)]);
        bounded({old.nodes-removed.nodes+replacement.nodes,old.bytes-removed.bytes+replacement.bytes,
                 std::max(old.depth,replacement.depth+1)});
        auto result=a[0].as_list();result[size_t(i)]=a[2];return Value::list(std::move(result));
    }
    case Prim::DropKey:{
        arity(a,2);require(a[0].kind()==K::Record,"E_TYPE","drop_key expects record");
        auto& k=text(a[1]);
        if(!a[0].as_record().contains(k))return a[0];
        auto result=a[0].as_record();result.erase(k);return Value::record(std::move(result));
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
            return Value::list(Value::List(list.begin()+lo,list.begin()+hi));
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
        require(r.ptr==s.data()+s.size()&&r.ec!=std::errc::invalid_argument,"E_TYPE","invalid decimal i64 text");
        require(r.ec!=std::errc::result_out_of_range,"E_OVERFLOW","decimal i64 outside range");
        require(r.ec==std::errc{},"E_TYPE","invalid decimal i64 text");return Value::i64(n);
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
        for(auto& x:list){auto n=checked_integer(x);require(n>=0&&n<=255,"E_BOUNDS","byte outside 0..255");out.push_back(char(n));}
        unicode_length(out);return Value::text(std::move(out));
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
        if(type.contains("resource")){
            auto v=scalar(T::OpaqueRef);v.name="resource:"+type.at("resource").as_text();return v;
        }
        if(type.contains("list")||type.contains("cell")){
            const bool is_list=type.contains("list");auto v=scalar(is_list?T::List:T::Cell);
            v.items.push_back(decode_type(type.at(is_list?"list":"cell"),variables));return v;
        }
        if(type.contains("record")){
            auto v=scalar(T::Record);
            for(auto& [k,t]:type.at("record").as_object()){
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
Value wrap_exit(const Function& fn,int32_t reason,Value v){
    require(reason>=0&&size_t(reason)<fn.exits.size(),"E_END","invalid end port");
    if(fn.exits.size()==1&&fn.exits.front()=="value")return v;
    auto out=Value::record({{"reason",Value::text(fn.exits[size_t(reason)])},{"value",std::move(v)}});
    validate_value(out);return out;
}
} // namespace bind
