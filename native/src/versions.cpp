#include "versions.hpp"
#include "value_ops.hpp"
#include "digest.hpp"
#include <algorithm>
#include <limits>
#include <random>

namespace bind {
namespace {
[[noreturn]] void bad_version(const char* message) {
    throw Error("E_VERSION",message);
}
std::string store_identity(){
    std::random_device random;
    constexpr char hex[]="0123456789abcdef";
    std::string result;result.reserve(32);
    for(int i=0;i<16;++i){auto x=static_cast<unsigned char>(random());result.push_back(hex[x>>4]);result.push_back(hex[x&15]);}
    return result;
}
struct ValidationFrame {
    const VersionStore* store;
    ValidationFrame* parent;
    bool reentered=false;
    static thread_local ValidationFrame* active;
    explicit ValidationFrame(const VersionStore* owner):store(owner),parent(active){active=this;}
    ~ValidationFrame(){active=parent;}
};
thread_local ValidationFrame* ValidationFrame::active=nullptr;
void check_policy(const ValidatorPolicy& policy){
    if(bool(policy.callback)!=!policy.id.empty()||policy.id.size()>128||
       policy.timeout<=std::chrono::milliseconds(0)||policy.timeout>std::chrono::hours(1))
        throw Error("E_VALIDATOR","invalid trusted validator policy");
}
void check_stop(std::stop_token stop){
    if(stop.stop_requested())throw Error("E_VALIDATOR_CANCELLED","validation cancelled");
}
ValidationControl control_for(const ValidatorPolicy& policy,std::stop_token stop){
    return {policy.callback?std::chrono::steady_clock::now()+policy.timeout:
            std::chrono::steady_clock::time_point::max(),stop};
}
bool hex_identity(std::string_view id,size_t size){
    return id.size()==size&&std::all_of(id.begin(),id.end(),[](char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');});
}
bool protected_identity(std::string_view id){return id.starts_with("p:");}
bool valid_identity(std::string_view id){
    return hex_identity(id,32)||(protected_identity(id)&&id.size()==99&&id[66]==':'&&
        hex_identity(id.substr(2,64),64)&&hex_identity(id.substr(67),32));
}
std::string protect_identity(std::string_view nonce,const ValidatorPolicy& policy){
    return "p:"+sha256_bytes(policy.id)+":"+std::string(nonce);
}
}
void ValidationControl::checkpoint() const {
    check_stop(stop);
    if(std::chrono::steady_clock::now()>=deadline)
        throw Error("E_VALIDATOR_TIMEOUT","validation deadline elapsed");
}
void VersionStore::reject_reentry() const {
    for(auto* active=ValidationFrame::active;active;active=active->parent){
        if(active->store==this){
            active->reentered=true;
            throw Error("E_VALIDATOR_REENTRY","validator cannot mutate its own version store");
        }
    }
}
VersionStore::VersionStore(const Json& graph,ValidatorPolicy validator,std::stop_token stop):
    validator_(std::move(validator)) {
    check_policy(validator_);check_stop(stop);
    // Validate/lower before converting/caching the accepted graph.
    auto program=std::make_shared<const Program>(lower(graph));
    base_=from_json(graph);
    store_id_=store_identity();
    if(validator_.callback)store_id_=protect_identity(store_id_,validator_);
    Snapshot initial{0,base_,{},std::make_shared<const Json>(graph),std::move(program),{}};
    const auto control=control_for(validator_,stop);
    initial.receipt=validate(1,initial,control);
    control.checkpoint();
    versions_.emplace(1,std::move(initial));
}
const VersionStore::Snapshot& VersionStore::require(std::uint64_t rev) const {
    auto it=versions_.find(rev);
    if(it==versions_.end())bad_version("unknown or reclaimed structure revision");
    return it->second;
}
void VersionStore::expect(std::optional<std::uint64_t> expected) const {
    if(expected && *expected!=head_)bad_version("stale expected structure revision");
}
std::uint64_t VersionStore::current() const {
    std::lock_guard guard(lock_);
    return head_;
}
std::size_t VersionStore::live() const {
    std::lock_guard guard(lock_);
    return versions_.size();
}
VersionPin VersionStore::pin(std::optional<std::uint64_t> rev) const {
    std::lock_guard guard(lock_);
    auto version=rev.value_or(head_);
    const auto& snapshot=require(version);
    return VersionPin{version,snapshot.program,snapshot.graph};
}
VersionStore::Path VersionStore::path_of(const Json::Array& input) {
    if(input.empty() || input.size()>192)bad_version("invalid bind path length");
    Path path;
    for(const auto& step:input){
        if(step.is_text()&&!step.as_text().empty())path.emplace_back(step.as_text());
        else if(step.is_int()&&step.as_int()>=0 &&
                static_cast<std::uint64_t>(step.as_int())<=std::numeric_limits<std::size_t>::max())
            path.emplace_back(static_cast<std::size_t>(step.as_int()));
        else bad_version("bind path requires stable map key or existing list index");
    }
    if(auto p=std::get_if<std::string>(&path.front()); p&&*p=="schema")
        bad_version("schema is not a structure binding");
    return path;
}
bool VersionStore::within(const Path& parent,const Path& child) {
    return parent.size()<=child.size()&&std::equal(parent.begin(),parent.end(),child.begin());
}
Value VersionStore::set_at(std::optional<Value> node,const Path& path,std::size_t index,const Value& value){
    if(index==path.size())return value;
    if(auto key=std::get_if<std::string>(&path[index])){
        Value::Record fields;
        if(node){
            if(node->kind()!=ValueKind::Record)bad_version("map path traverses non-map");
            fields=node->as_record();
        }
        auto found=fields.find(*key);
        std::optional<Value> old;
        if(found!=fields.end())old=found->second;
        fields[*key]=set_at(std::move(old),path,index+1,value);
        return Value::record(std::move(fields));
    }
    auto i=std::get<std::size_t>(path[index]);
    if(!node||node->kind()!=ValueKind::List||i>=node->as_list().size())
        bad_version("array bind requires an existing index; replace whole array to change order/length");
    Value::List items=node->as_list();
    items[i]=set_at(items[i],path,index+1,value);
    return Value::list(std::move(items));
}
Value VersionStore::get_at(Value value,const Path& path){
    for(const auto& segment:path){
        if(auto key=std::get_if<std::string>(&segment)){
            if(value.kind()!=ValueKind::Record||!value.as_record().contains(*key))bad_version("missing bind path");
            Value child=value.as_record().at(*key);
            value=std::move(child); // copy child before dropping parent snapshot
        } else {
            auto i=std::get<std::size_t>(segment);
            if(value.kind()!=ValueKind::List||i>=value.as_list().size())bad_version("missing bind list index");
            Value child=value.as_list()[i];value=std::move(child);
        }
    }
    return value;
}
Value VersionStore::resolved(const Overlays& overrides) const {
    auto graph=base_;
    std::vector<const Overlays::value_type*> order;
    order.reserve(overrides.size());
    for(const auto& field:overrides)order.push_back(&field);
    std::sort(order.begin(),order.end(),[](const auto* a,const auto* b){
        if(a->first.size()!=b->first.size())return a->first.size()<b->first.size();
        return a->first<b->first;
    });
    for(auto* field:order)graph=set_at(graph,field->first,0,field->second);
    return graph;
}
std::vector<std::string> VersionStore::incompatibilities(const Program& old,const Program& new_program){
    std::vector<std::string> issues;
    if(old.functions[old.entry].id!=new_program.functions[new_program.entry].id)
        issues.push_back("entry changed");
    for(const auto& a:old.functions){
        if(new_program.by_import.contains(a.id))issues.push_back(a.id+" local definition replaced by import");
        auto found=new_program.by_id.find(a.id);
        if(found==new_program.by_id.end())continue; // new checked graph has no dangling private refs
        const auto& b=new_program.functions[found->second];
        // Slot identities, not presentation order, are interface identity.
        std::map<std::string,Json> a_ports,b_ports;
        for(std::size_t i=0;i<a.ports.size();++i)a_ports.emplace(a.ports[i],a.param_types[i]);
        for(std::size_t i=0;i<b.ports.size();++i)b_ports.emplace(b.ports[i],b.param_types[i]);
        if(a_ports!=b_ports)issues.push_back(a.id+" parameter slots changed");
        if(!(a.returns==b.returns))issues.push_back(a.id+" return type changed");
        if(a.exits!=b.exits)issues.push_back(a.id+" exit interface changed");
        if(a.type_params!=b.type_params)issues.push_back(a.id+" type parameters changed");
    }
    for(const auto& a:old.imports){
        auto found=new_program.by_import.find(a.id);
        if(found==new_program.by_import.end()){
            issues.push_back(a.id+" foreign dependency removed or changed ownership");
            continue;
        }
        const auto& b=new_program.imports[found->second];
        std::map<std::string,Json> a_ports,b_ports;
        for(size_t i=0;i<a.ports.size();++i)a_ports.emplace(a.ports[i],a.param_types[i]);
        for(size_t i=0;i<b.ports.size();++i)b_ports.emplace(b.ports[i],b.param_types[i]);
        if(a.package!=b.package||a.version!=b.version||a.operation!=b.operation||a.abi!=b.abi||
           a_ports!=b_ports||!(a.returns==b.returns))
            issues.push_back(a.id+" foreign package/version/signature changed");
    }
    return issues;
}
Json VersionStore::validate(std::uint64_t rev,const Snapshot& candidate,const ValidationControl& control) const {
    control.checkpoint();
    if(!validator_.callback)return {};
    // The hash fixes *both* resolved executable and future unbind semantics.
    // It excludes the receipt itself (no circular hash).
    auto envelope=make_envelope(rev,candidate);
    ValidationCandidate view{store_id_,candidate.parent,rev,envelope.at("content_hash").as_text(),
                             sha256_bytes(dump(envelope)),candidate.graph,candidate.program};
    control.checkpoint();
    ValidationFrame frame(this);
    bool accepted=false;
    try {
        accepted=validator_.callback(view,control);
    } catch(const std::exception& error) {
        control.checkpoint(); // cancellation/deadline wins even upon a throw
        if(frame.reentered)throw Error("E_VALIDATOR_REENTRY","validator attempted a nested store mutation");
        throw Error("E_VALIDATOR_THROW",std::string("validator threw: ")+error.what());
    } catch(...) {
        control.checkpoint();
        if(frame.reentered)throw Error("E_VALIDATOR_REENTRY","validator attempted a nested store mutation");
        throw Error("E_VALIDATOR_THROW","validator threw a non-standard exception");
    }
    control.checkpoint();
    if(frame.reentered)throw Error("E_VALIDATOR_REENTRY","validator attempted a nested store mutation");
    if(!accepted)throw Error("E_VALIDATOR_REJECT","independent validator rejected candidate: "+validator_.id);
    return Json::Object{{"id",validator_.id},{"status","accepted"},{"store_id",store_id_},
        {"parent",candidate.parent?Json(static_cast<int64_t>(candidate.parent)):Json()},
        {"revision",static_cast<int64_t>(rev)},{"content_hash",view.content_hash},
        {"snapshot_hash",view.snapshot_hash}};
}
std::uint64_t VersionStore::publish(Value value,Overlays overlays,std::uint64_t parent,std::uint64_t rev,
                                    std::shared_ptr<const Program> old,bool allow_incompatible,std::stop_token stop){
    check_stop(stop);
    // Whole-candidate check/validation outside the publication lock. Nothing
    // is observable as a revision until the exact parent+next CAS succeeds.
    auto graph=std::make_shared<const Json>(to_json(value));
    auto program=std::make_shared<const Program>(lower(*graph));
    auto issues=incompatibilities(*old,*program);
    if(!issues.empty()&&!allow_incompatible)
        throw Error("E_VERSION","incompatible structure: "+issues.front());
    if(rev>static_cast<uint64_t>(std::numeric_limits<int64_t>::max()))bad_version("revision transport identity exhausted");
    Snapshot candidate{parent,std::move(value),std::move(overlays),std::move(graph),std::move(program),{}};
    const auto control=control_for(validator_,stop);
    candidate.receipt=validate(rev,candidate,control);
    std::lock_guard guard(lock_);
    control.checkpoint(); // linearization point for admission vs stop/deadline
    if(head_!=parent||next_!=rev)bad_version("stale validated structure candidate");
    versions_.emplace(rev,std::move(candidate));
    ++next_;head_=rev;
    return rev;
}
std::uint64_t VersionStore::bind(const Json::Array& input,const Json& value,
                                 std::optional<std::uint64_t> expected,bool allow_incompatible,std::stop_token stop){
    reject_reentry();check_stop(stop);
    auto path=path_of(input);
    std::uint64_t parent,rev;
    Value old_value;
    Overlays overlays;
    std::shared_ptr<const Program> old_program;
    {
        std::lock_guard guard(lock_);
        expect(expected);
        parent=head_;rev=next_;
        const auto& snapshot=require(parent);
        overlays=snapshot.overlays;old_value=snapshot.value;old_program=snapshot.program;
    }
    bool changed=false;
    for(auto it=overlays.begin();it!=overlays.end();){
        if(within(path,it->first)){it=overlays.erase(it);changed=true;}
        else ++it;
    }
    if(value.is_null()){
        if(!changed){
            std::lock_guard guard(lock_);check_stop(stop);expect(parent);return head_;
        }
        auto graph=resolved(overlays); // resolve before moving overlay map
        return publish(std::move(graph),std::move(overlays),parent,rev,std::move(old_program),allow_incompatible,stop);
    }
    auto replacement=from_json(value);
    auto graph=set_at(old_value,path,0,replacement);
    overlays.emplace(path,std::move(replacement));
    return publish(std::move(graph),std::move(overlays),parent,rev,std::move(old_program),allow_incompatible,stop);
}
std::uint64_t VersionStore::rollback(std::uint64_t target,
                                     std::optional<std::uint64_t> expected,bool allow_incompatible,std::stop_token stop){
    reject_reentry();check_stop(stop);
    std::uint64_t parent,rev;
    Value value;
    Overlays overlays;
    std::shared_ptr<const Program> old_program;
    {
        std::lock_guard guard(lock_);
        expect(expected);
        parent=head_;rev=next_;old_program=require(parent).program;
        const auto& snapshot=require(target);
        value=snapshot.value;overlays=snapshot.overlays;
    }
    return publish(std::move(value),std::move(overlays),parent,rev,std::move(old_program),allow_incompatible,stop);
}
VersionSweep VersionStore::collect(){
    reject_reentry();
    std::lock_guard guard(lock_);
    VersionSweep result;
    for(auto it=versions_.begin();it!=versions_.end();){
        // Store owns one pin; any VM, closure or historical holder owns
        // another shared Program or graph pin. Programs contain immutable
        // acyclic IR, so this is not the language-object collector.
        if(it->first==head_||it->second.program.use_count()>1||it->second.graph.use_count()>1){
            ++it;continue;
        }
        result.removed.push_back(it->first);it=versions_.erase(it);
    }
    result.reclaimed=result.removed.size();result.live=versions_.size();result.head=head_;
    return result;
}
bool VersionStore::shares(std::uint64_t first,std::uint64_t second,const Json::Array& input) const {
    const auto path=path_of(input);
    std::lock_guard guard(lock_);
    auto a=get_at(require(first).value,path),b=get_at(require(second).value,path);
    auto* p=a.container_identity();
    return p!=nullptr&&p==b.container_identity();
}

Json VersionStore::make_envelope(uint64_t id,const Snapshot& snapshot) const {
    Json::Array overlays;
    for(const auto& [path,value]:snapshot.overlays){
        Json::Array encoded;
        for(const auto& part:path){
            if(const auto* key=std::get_if<std::string>(&part))encoded.emplace_back(*key);
            else encoded.emplace_back(static_cast<int64_t>(std::get<size_t>(part)));
        }
        overlays.emplace_back(Json::Object{{"path",std::move(encoded)},{"value",to_json(value)}});
    }
    Json envelope=Json::Object{{"schema",1},{"store_id",store_id_},{"revision",static_cast<int64_t>(id)},
        {"parent",snapshot.parent?Json(static_cast<int64_t>(snapshot.parent)):Json()},
        {"base",to_json(base_)},{"graph",*snapshot.graph},{"overlays",std::move(overlays)},
        {"content_hash",sha256_bytes(dump(*snapshot.graph))}};
    return envelope;
}
Json VersionStore::validation_receipt(std::optional<uint64_t> revision) const {
    std::lock_guard guard(lock_);
    return require(revision.value_or(head_)).receipt;
}
Json VersionStore::export_snapshot(std::optional<uint64_t> revision) const {
    std::lock_guard guard(lock_);
    auto id=revision.value_or(head_);
    const auto& snapshot=require(id);
    auto envelope=make_envelope(id,snapshot);
    if(!snapshot.receipt.is_null())envelope.as_object().emplace("validator",snapshot.receipt);
    envelope.as_object().emplace("transport_hash",sha256_bytes(dump(envelope)));
    return envelope;
}
std::unique_ptr<VersionStore> VersionStore::restore_snapshot(const Json& envelope,ValidatorPolicy validator,
        std::stop_token stop,std::optional<std::string> expected_store_id) {
    check_policy(validator);check_stop(stop);
    // Round-trip through checked value transport first to bound host-supplied
    // arbitrary Json before any recursive serialization.
    auto checked=to_json(from_json(envelope));
    if(!checked.is_object()||checked.as_object().size()!=(checked.contains("validator")?10:9)||
       !checked.contains("schema")||!checked.contains("store_id")||!checked.contains("revision")||
       !checked.contains("parent")||!checked.contains("base")||!checked.contains("graph")||
       !checked.contains("overlays")||!checked.contains("content_hash")||!checked.contains("transport_hash"))
        bad_version("malformed immutable snapshot envelope");
    if(!checked.at("schema").is_int()||checked.at("schema").as_int()!=1||
       !checked.at("store_id").is_text()||!valid_identity(checked.at("store_id").as_text())||
       !checked.at("revision").is_int()||checked.at("revision").as_int()<1||
       !checked.at("content_hash").is_text()||!checked.at("transport_hash").is_text()||
       !checked.at("overlays").is_array())bad_version("invalid snapshot identity");
    auto id=static_cast<uint64_t>(checked.at("revision").as_int());
    uint64_t parent=0;
    if(!checked.at("parent").is_null()){
        if(!checked.at("parent").is_int()||checked.at("parent").as_int()<1||
           static_cast<uint64_t>(checked.at("parent").as_int())>=id)bad_version("invalid prior revision");
        parent=static_cast<uint64_t>(checked.at("parent").as_int());
    }
    auto hash=checked.at("transport_hash").as_text();
    checked.as_object().erase("transport_hash");
    if(hash!=sha256_bytes(dump(checked)))bad_version("snapshot transport hash mismatch");
    if(checked.at("content_hash").as_text()!=sha256_bytes(dump(checked.at("graph"))))
        bad_version("snapshot content hash mismatch");
    const auto& input_id=checked.at("store_id").as_text();
    const bool protected_snapshot=protected_identity(input_id);
    if(expected_store_id&&input_id!=*expected_store_id)
        bad_version("snapshot does not match host-pinned store identity");
    if(protected_snapshot!=checked.contains("validator"))
        throw Error("E_VALIDATOR","validator receipt missing or inconsistent with protected store identity");
    Json historical_receipt;
    if(protected_snapshot){
        historical_receipt=checked.at("validator");
        if(!validator.callback||input_id.substr(2,64)!=sha256_bytes(validator.id)||!historical_receipt.contains("id")||
            historical_receipt.at("id")!=Json(validator.id))
            throw Error("E_VALIDATOR","protected snapshot requires matching explicit trusted validator");
    }
    if(!protected_snapshot&&validator.callback&&expected_store_id)
        throw Error("E_VALIDATOR","adopting a legacy snapshot requires a new protected store identity");
    auto store=std::make_unique<VersionStore>(checked.at("base"));
    Overlays overlays;
    for(const auto& item:checked.at("overlays").as_array()){
        if(!item.is_object()||item.as_object().size()!=2||!item.contains("path")||!item.contains("value")||
           !item.at("path").is_array()||item.at("value").is_null())bad_version("invalid stored overlay");
        auto path=path_of(item.at("path").as_array());
        if(!overlays.emplace(std::move(path),from_json(item.at("value"))).second)
            bad_version("duplicate stored overlay");
    }
    auto materialized=store->resolved(overlays);
    auto graph=std::make_shared<const Json>(to_json(materialized));
    if(!(*graph==checked.at("graph")))bad_version("snapshot base/overlay do not reconstruct graph");
    auto program=std::make_shared<const Program>(lower(*graph));
    store->store_id_=!protected_snapshot&&validator.callback?protect_identity(store_identity(),validator):input_id;
    store->validator_=std::move(validator);
    Snapshot candidate{parent,std::move(materialized),std::move(overlays),std::move(graph),std::move(program),{}};
    const auto control=control_for(store->validator_,stop);
    candidate.receipt=store->validate(id,candidate,control); // not historical authority
    if(protected_snapshot&&candidate.receipt!=historical_receipt)
        throw Error("E_VALIDATOR","historical validation receipt does not match exact snapshot");
    control.checkpoint();
    store->versions_.clear();
    store->versions_.emplace(id,std::move(candidate));
    store->head_=id;store->next_=id+1;
    return store;
}
} // namespace bind
