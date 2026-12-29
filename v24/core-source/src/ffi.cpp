#include "ffi.hpp"
#include "value_ops.hpp"
#include <algorithm>
#include <cstddef>
#include <cstring>
#include <mutex>
#include <numeric>
#include <utility>

namespace bind {
namespace {
[[noreturn]] void fail(const char* code,const std::string& message){throw Error(code,message);}
void need(bool ok,const char* code,const std::string& message){if(!ok)fail(code,message);}
std::string ident(const char* p){
    need(p!=nullptr,"E_FFI_ABI","missing manifest identity");
    const auto n=strnlen(p,257);
    need(n>0&&n<=256,"E_FFI_ABI","invalid manifest identity");
    return std::string(p,n);
}
void table(size_t n,const void* ptr){need(n<=128&&(!n||ptr),"E_FFI_ABI","invalid manifest table");}
constexpr size_t bytes_max=1024*1024;
using Key=std::pair<std::string,std::string>;
using RefKey=std::pair<uint64_t,uint64_t>;

struct Ticket {
    std::mutex lock;
    void* ptr=nullptr;
    std::string package,version,type;
    BindCRelease release_fn=nullptr;
    bool release(){
        std::lock_guard guard(lock);
        if(!ptr)return false;
        auto* old=ptr;ptr=nullptr;
        release_fn(old);
        return true;
    }
    ~Ticket(){try{release();}catch(...){}}
};

struct Provider {
    const BindCManifest* manifest=nullptr;
    std::map<std::string,const BindCLayout*,std::less<>> layouts;
    std::map<std::string,const BindCResource*,std::less<>> resources;
    std::map<std::string,const BindCOperation*,std::less<>> ops;
    std::set<std::string> granted;
};

size_t field_size(uint32_t kind) {
    if(kind==BC_I64)return sizeof(int64_t);
    if(kind==BC_BOOL)return sizeof(uint8_t);
    fail("E_FFI_ABI","unsupported C layout field kind");
}
size_t field_align(uint32_t kind) {
    if(kind==BC_I64)return alignof(int64_t);
    if(kind==BC_BOOL)return alignof(uint8_t);
    fail("E_FFI_ABI","unsupported C layout field kind");
}
Json bind_type(const Provider& p,const BindCType& t) {
    switch(t.kind){
    case BC_UNIT:case BC_I64:case BC_BOOL:
        need(!t.identity&&t.bound==0,"E_FFI_ABI","unexpected scalar metadata");
        return t.kind==BC_UNIT?Json("unit"):t.kind==BC_I64?Json("i64"):Json("bool");
    case BC_BYTES:
        need(!t.identity&&t.bound>0&&t.bound<=bytes_max,"E_FFI_ABI","invalid bytes bound");
        return Json::Object{{"list","i64"}};
    case BC_HANDLE:{
        auto id=ident(t.identity);
        need(t.bound==0&&p.resources.contains(id),"E_FFI_ABI","unknown opaque resource type");
        return Json::Object{{"resource",id}};
    }
    case BC_STRUCT:{
        auto id=ident(t.identity);
        auto it=p.layouts.find(id);
        need(t.bound==0&&it!=p.layouts.end(),"E_FFI_ABI","unknown C struct layout");
        Json::Object fields;
        for(size_t i=0;i<it->second->field_count;++i){
            const auto& f=it->second->fields[i];
            fields.emplace(f.id, f.kind==BC_I64?"i64":"bool");
        }
        return Json::Object{{"record",std::move(fields)}};
    }
    default:fail("E_FFI_ABI","unknown C ABI type");
    }
}

Provider validate_provider(const BindCManifest& m,const std::set<std::string>& grants){
    need(m.magic==BIND_C_MAGIC&&m.abi_version==BIND_C_ABI_VERSION&&m.endian_tag==0x01020304&&
         m.manifest_size==sizeof(BindCManifest)&&m.arg_size==sizeof(BindCArg)&&
         m.result_size==sizeof(BindCResult)&&m.pointer_size==sizeof(void*)&&
         m.size_t_size==sizeof(size_t)&&m.i64_size==sizeof(int64_t),
         "E_FFI_ABI","C ABI manifest/platform layout mismatch");
    ident(m.package);ident(m.version);
    table(m.layout_count,m.layouts);table(m.resource_count,m.resources);table(m.operation_count,m.operations);
    Provider p;p.manifest=&m;
    for(size_t i=0;i<m.layout_count;++i){
        const auto& l=m.layouts[i];auto id=ident(l.id);table(l.field_count,l.fields);
        need(l.size>0&&l.size<=4096&&l.alignment>0&&l.alignment<=alignof(std::max_align_t)&&
             !(l.alignment&(l.alignment-1))&&l.size%l.alignment==0,
             "E_FFI_ABI","invalid C struct size/alignment");
        std::set<std::string> names;std::vector<bool> occupied(l.size);
        for(size_t j=0;j<l.field_count;++j){
            const auto& f=l.fields[j];auto name=ident(f.id);
            auto size=field_size(f.kind),align=field_align(f.kind);
            need(names.insert(name).second&&align<=l.alignment&&f.offset%align==0&&
                 f.offset<=l.size&&size<=l.size-f.offset,"E_FFI_ABI","invalid field offset/alignment");
            for(size_t n=f.offset;n<f.offset+size;++n){
                need(!occupied[n],"E_FFI_ABI","overlapping C struct fields");occupied[n]=true;
            }
        }
        need(p.layouts.emplace(id,&l).second,"E_FFI_ABI","duplicate C layout");
    }
    for(size_t i=0;i<m.resource_count;++i){
        const auto& r=m.resources[i];
        need(r.release&&p.resources.emplace(ident(r.id),&r).second,"E_FFI_ABI","invalid resource descriptor");
    }
    for(size_t i=0;i<m.operation_count;++i){
        const auto& o=m.operations[i];auto id=ident(o.name);table(o.argc,o.ports);
        need(o.argc<=32,"E_FFI_ABI","operation arity limit");
        std::set<std::string> ports;
        for(size_t j=0;j<o.argc;++j){
            const auto& port=o.ports[j];
            need(ports.insert(ident(port.id)).second,"E_FFI_ABI","duplicate C port");
            (void)bind_type(p,port.type);
        }
        (void)bind_type(p,o.result);
        if(o.flags==BC_RELEASE_HANDLE){
            need(!o.invoke&&o.argc==1&&o.ports[0].type.kind==BC_HANDLE&&o.result.kind==BC_UNIT,
                 "E_FFI_ABI","invalid consuming handle release signature");
        }else need(o.flags==0&&o.invoke,"E_FFI_ABI","invalid C adapter entry");
        need(p.ops.emplace(id,&o).second,"E_FFI_ABI","duplicate C operation");
    }
    for(auto& name:grants)need(p.ops.contains(name),"E_FFI_DENIED","unknown granted C operation");
    p.granted=grants;
    return p;
}

const BindCOperation& check_signature(const Provider& p,const Import& imp){
    need(imp.abi=="bind-c-v1","E_FFI_ABI","import ABI mismatch");
    need(p.granted.contains(imp.operation),"E_FFI_DENIED","foreign operation was not granted");
    const auto& o=*p.ops.at(imp.operation);
    need(imp.ports.size()==o.argc&&imp.param_types.size()==o.argc,"E_FFI_SIGNATURE","foreign arity mismatch");
    std::map<std::string,Json,std::less<>> declared,actual;
    for(size_t i=0;i<imp.ports.size();++i)
        need(declared.emplace(imp.ports[i],imp.param_types[i]).second,"E_FFI_SIGNATURE","duplicate import port");
    for(size_t i=0;i<o.argc;++i)actual.emplace(o.ports[i].id,bind_type(p,o.ports[i].type));
    need(declared==actual&&imp.returns==bind_type(p,o.result),"E_FFI_SIGNATURE","foreign typed signature mismatch");
    return o;
}

int64_t checked_number(const Value& value,uint32_t kind){
    if(kind==BC_I64){
        need(value.kind()==ValueKind::I64,"E_FFI_TYPE","expected i64 at C ABI");
        return value.as_i64();
    }
    need(value.kind()==ValueKind::Bool,"E_FFI_TYPE","expected bool at C ABI");
    return value.as_bool()?1:0;
}
void pack_struct(const BindCLayout& layout,const Value& value,std::vector<uint8_t>& buffer){
    need(value.kind()==ValueKind::Record&&value.as_record().size()==layout.field_count,
         "E_FFI_TYPE","C struct requires exact named fields");
    buffer.assign(layout.size,0); // padding is not language data
    for(size_t i=0;i<layout.field_count;++i){
        const auto& f=layout.fields[i];auto it=value.as_record().find(f.id);
        need(it!=value.as_record().end(),"E_FFI_TYPE","missing C struct field");
        auto number=checked_number(it->second,f.kind);
        if(f.kind==BC_I64)std::memcpy(buffer.data()+f.offset,&number,sizeof number);
        else {auto b=static_cast<uint8_t>(number);std::memcpy(buffer.data()+f.offset,&b,sizeof b);}
    }
}
Value unpack_struct(const BindCLayout& layout,const std::vector<uint8_t>& buffer){
    Value::Record result;
    for(size_t i=0;i<layout.field_count;++i){
        auto& f=layout.fields[i];
        if(f.kind==BC_I64){int64_t n;std::memcpy(&n,buffer.data()+f.offset,sizeof n);result.emplace(f.id,Value::i64(n));}
        else {uint8_t b;std::memcpy(&b,buffer.data()+f.offset,sizeof b);
            need(b<=1,"E_FFI_ABI","C returned noncanonical bool field");result.emplace(f.id,Value::boolean(b==1));}
    }
    return Value::record(std::move(result));
}

} // namespace
struct HostRegistry::Impl {
    mutable std::mutex lock;
    std::map<Key,Provider> providers;
    std::map<RefKey,std::weak_ptr<Ticket>> handles;
    size_t allocations=0;
    const Provider& provider(const Import& imp) const {
        auto i=providers.find({imp.package,imp.version});
        need(i!=providers.end(),"E_FFI_DENIED","foreign package/version not granted");
        return i->second;
    }
    std::shared_ptr<Ticket> checked_handle(const Import& imp,const BindCType& type,const Value& value,Heap& heap){
        need(value.kind()==ValueKind::Ref,"E_FFI_HANDLE","opaque resource handle required");
        auto ref=value.as_ref();auto i=handles.find({ref.heap,ref.id});
        need(i!=handles.end(),"E_FFI_HANDLE","unknown opaque resource handle");
        auto ticket=i->second.lock();
        need(bool(ticket)&&ticket->package==imp.package&&ticket->version==imp.version&&ticket->type==type.identity,
             "E_FFI_HANDLE","wrong, expired or foreign resource identity");
        try{need(heap.resource_type(ref)==ticket->type,"E_FFI_HANDLE","foreign resource heap identity");}
        catch(const HeapError&){fail("E_FFI_HANDLE","stale or foreign resource reference");}
        return ticket;
    }
};

HostRegistry::HostRegistry():p_(std::make_unique<Impl>()){}
HostRegistry::~HostRegistry()=default;
std::shared_ptr<HostRegistry> HostRegistry::with_builtin_c(){
    auto registry=std::make_shared<HostRegistry>();
    registry->grant(bind_builtin_c_v1,{"i64_add","pair_adjust","bytes_reverse","counter_new","counter_add","counter_close"});
    return registry;
}
void HostRegistry::grant(const BindCManifest& manifest,const std::set<std::string>& operations){
    Provider p=validate_provider(manifest,operations);
    std::lock_guard guard(p_->lock);
    need(p_->providers.emplace(Key{ident(manifest.package),ident(manifest.version)},std::move(p)).second,
         "E_FFI_DENIED","foreign package/version already registered; no moving capability");
}
void HostRegistry::require_import(const Import& imp) const {
    std::lock_guard guard(p_->lock);
    (void)check_signature(p_->provider(imp),imp);
}

Value HostRegistry::invoke(const Import& imp,const ForeignArguments& bindings,Heap& heap,uint64_t context,uint64_t revision){
    (void)context;(void)revision;
    std::lock_guard guard(p_->lock);
    const auto& p=p_->provider(imp);
    const auto& op=check_signature(p,imp);
    need(bindings.size()==op.argc,"E_FFI_SIGNATURE","missing or extra foreign arguments");
    std::vector<BindCArg> args(op.argc);
    std::vector<std::vector<uint8_t>> buffers(op.argc);
    std::map<size_t,std::shared_ptr<Ticket>> handles;
    for(size_t i=0;i<op.argc;++i){
        auto& declared=op.ports[i];
        auto at=bindings.find(declared.id);
        need(at!=bindings.end(),"E_FFI_SIGNATURE","missing stable C port");
        const Value& value=at->second;
        validate_value(value);
        auto& a=args[i];a.kind=declared.type.kind;
        switch(a.kind){
        case BC_UNIT:need(value.kind()==ValueKind::Unit,"E_FFI_TYPE","expected unit");break;
        case BC_I64:case BC_BOOL:a.number=checked_number(value,a.kind);break;
        case BC_BYTES:{
            need(value.kind()==ValueKind::List&&value.as_list().size()<=declared.type.bound,
                 "E_FFI_BOUNDS","bytes input exceeds declared maximum");
            buffers[i].reserve(value.as_list().size());
            for(auto& b:value.as_list()){
                need(b.kind()==ValueKind::I64&&b.as_i64()>=0&&b.as_i64()<=255,
                     "E_FFI_BOUNDS","byte must be i64 in 0..255");
                buffers[i].push_back(static_cast<uint8_t>(b.as_i64()));
            }
            a.data=buffers[i].data();a.size=buffers[i].size();break;
        }
        case BC_STRUCT:{
            pack_struct(*p.layouts.at(declared.type.identity),value,buffers[i]);
            a.data=buffers[i].data();a.size=buffers[i].size();break;
        }
        case BC_HANDLE:handles.emplace(i,p_->checked_handle(imp,declared.type,value,heap));break;
        default:fail("E_FFI_ABI","invalid argument ABI kind");
        }
    }
    if(op.flags==BC_RELEASE_HANDLE){
        auto ticket=handles.at(0);
        need(ticket->release(),"E_FFI_HANDLE","opaque resource already closed");
        auto ref=bindings.at(op.ports[0].id).as_ref();
        p_->handles.erase({ref.heap,ref.id});
        return {};
    }
    // Retain and lock actual handle tickets during the synchronous call.
    // Shared handle inputs are locked just once; cleanup cannot free one
    // while the trusted C operation is using it.
    std::set<Ticket*> unique;
    for(auto& [i,ticket]:handles)unique.insert(ticket.get());
    std::vector<std::unique_lock<std::mutex>> locks;
    for(auto* ticket:unique)locks.emplace_back(ticket->lock);
    for(auto& [i,ticket]:handles){
        need(ticket->ptr!=nullptr,"E_FFI_HANDLE","opaque resource already closed");
        args[i].handle=ticket->ptr;
    }
    // Only caller-allocated bounded output memory is read back.
    std::vector<uint8_t> output;
    if(op.result.kind==BC_BYTES)output.resize(op.result.bound);
    if(op.result.kind==BC_STRUCT)output.resize(p.layouts.at(op.result.identity)->size);
    BindCResult result={op.result.kind,0,output.data(),output.size(),0,nullptr};
    int status=op.invoke(args.data(),args.size(),&result); // exact fixed C signature
    // If a trusted adapter produced a handle even on failure, reclaim it.
    std::shared_ptr<Ticket> returned;
    if(op.result.kind==BC_HANDLE&&result.handle){
        auto resource=p.resources.at(op.result.identity);
        // A newly returned pointer has ownership immediately, even if
        // creating the host ticket itself throws during allocation.
        std::unique_ptr<void,BindCRelease> owned(result.handle,resource->release);
        returned=std::make_shared<Ticket>();
        returned->package=imp.package;returned->version=imp.version;returned->type=op.result.identity;
        returned->release_fn=resource->release;returned->ptr=owned.release();
    }
    if(status!=BC_OK){
        if(status==BC_OVERFLOW)fail("E_OVERFLOW","C adapter signed overflow");
        if(status==BC_RESOURCE)fail("E_RESOURCE","C adapter resource failure");
        fail("E_FFI_CALL","C adapter returned failure status "+std::to_string(status));
    }
    need(result.kind==op.result.kind&&result.data==output.data()&&result.capacity==output.size()&&
         result.size<=output.size(),"E_FFI_ABI","C adapter output bounds or shape mismatch");
    need(op.result.kind==BC_HANDLE||result.handle==nullptr,"E_FFI_ABI","unexpected native pointer result");
    switch(op.result.kind){
    case BC_UNIT:need(result.size==0,"E_FFI_ABI","unexpected unit payload");return {};
    case BC_I64:return Value::i64(result.number);
    case BC_BOOL:need(result.number==0||result.number==1,"E_FFI_ABI","invalid returned boolean");return Value::boolean(result.number==1);
    case BC_BYTES:{
        Value::List bytes;bytes.reserve(result.size);
        for(size_t i=0;i<result.size;++i)bytes.push_back(Value::i64(output[i]));
        return Value::list(std::move(bytes));
    }
    case BC_STRUCT:{
        const auto& layout=*p.layouts.at(op.result.identity);
        need(result.size==layout.size,"E_FFI_ABI","C struct result size mismatch");
        return unpack_struct(layout,output);
    }
    case BC_HANDLE:{
        need(bool(returned),"E_FFI_HANDLE","C adapter returned null handle");
        if(++p_->allocations%128==0){
            for(auto i=p_->handles.begin();i!=p_->handles.end();){
                if(i->second.expired())i=p_->handles.erase(i);else ++i;
            }
        }
        auto ref=heap.allocate_typed_resource(returned->type,Value::unit(),[returned](Value){returned->release();});
        try{p_->handles.emplace(RefKey{ref.heap,ref.id},returned);}
        catch(...){returned->release();throw;}
        return Value::ref(ref);
    }
    default:fail("E_FFI_ABI","invalid result ABI kind");
    }
}
} // namespace bind
