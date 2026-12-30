#include "event_bridge.hpp"
#include "scheduler.hpp"
#include <atomic>
#include <algorithm>
#include <mutex>
#include <random>
#include <set>
#include <deque>

namespace bind::sched {
namespace {
using Clock=std::chrono::steady_clock;using Key=std::pair<uint64_t,uint64_t>;
using T=TypeSpec::Kind;
void need(bool ok,const char* code,const char* text){if(!ok)throw Error(code,text);}
Key key(BindEventToken t){return {t.hi,t.lo};}
bool valid_id(std::string_view id){
    if(id.empty()||id.size()>128)return false;
    for(unsigned char c:id)if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||
                              (c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return false;
    return true;
}
void concrete_data(const Json& t,size_t& nodes,size_t& bytes,size_t depth=0){
    need(depth<=32,"E_CALLBACK_TYPE","callback type too deep");
    need(++nodes<=4096&&bytes<=65536-32,"E_RESOURCE","callback type too large");bytes+=32;
    if(t.is_text()){
        const auto& s=t.as_text();
        need(s=="i64"||s=="bool"||s=="text"||s=="unit","E_CALLBACK_TYPE","callback requires concrete data type");
        return;
    }
    need(t.is_object()&&t.as_object().size()==1,"E_CALLBACK_TYPE","invalid callback type");
    if(t.contains("list")){concrete_data(t.at("list"),nodes,bytes,depth+1);return;}
    need(t.contains("record")&&t.at("record").is_object(),"E_CALLBACK_TYPE","callback cannot carry authority handles");
    for(auto& [k,v]:t.at("record").as_object()){
        need(!k.empty()&&k.size()<=256,"E_CALLBACK_TYPE","invalid callback record key");
        need(k.size()<=65536-bytes,"E_RESOURCE","callback type too large");bytes+=k.size();
        concrete_data(v,nodes,bytes,depth+1);
    }
}
}
struct EventBridge::Impl {
    enum class State { Open,Queued,Scheduled,Delivered,Revoked,Expired };
    struct Grant {Json declaration;TypeSpec type;};
    struct Entry {
        CallbackTicket ticket;int64_t due,deadline;Clock::time_point wall_deadline;
        std::shared_ptr<const Grant> grant;State state=State::Open;std::optional<Value> payload;
    };
    size_t capacity;
    mutable std::mutex lock;
    std::map<std::string,std::shared_ptr<const Grant>,std::less<>> grants;
    std::map<Key,Entry> entries;
    std::deque<Key> queued;
    std::atomic<bool> hint=false;
    bool closed=false;
    std::map<std::string,uint64_t,std::less<>> count;
    std::random_device rng;
    Heap type_heap;
    explicit Impl(size_t cap):capacity(cap){
        need(cap>0&&cap<=65536,"E_RESOURCE","invalid callback mailbox capacity");
        for(auto k:{"issued","accepted","delivered","duplicate","wrong_identity","wrong_type","expired",
                    "revoked","unknown","dropped","revocations"})count.emplace(k,0);
    }
    uint64_t random64(){
        uint64_t n=0;
        for(unsigned i=0;i<4;++i)n=(n<<16)|(uint64_t(rng())&0xffff);
        return n;
    }
    int ack(const char* name,int status){++count[name];return status;}
    bool terminal(State s) const{return s==State::Delivered||s==State::Revoked||s==State::Expired;}
    void finish(Entry& e,State s){e.state=s;e.payload.reset();}
};
EventBridge::EventBridge(size_t capacity):p_(std::make_unique<Impl>(capacity)){}
EventBridge::~EventBridge()=default;
bool EventBridge::reserved(std::string_view event){return event.starts_with(callback_prefix);}
void EventBridge::grant(std::string capability,const Json& data_type){
    need(valid_id(capability),"E_CAPABILITY","invalid callback capability ID");
    size_t nodes=0,bytes=0;concrete_data(data_type,nodes,bytes);
    need(dump(data_type).size()<=65536,"E_RESOURCE","callback type descriptor too large");
    auto grant=std::make_shared<const Impl::Grant>(Impl::Grant{data_type,decode_type(data_type)});
    std::lock_guard g(p_->lock);
    need(!p_->closed,"E_CALLBACK_CLOSED","callback mailbox closed");
    if(auto it=p_->grants.find(capability);it!=p_->grants.end()){
        need(it->second->declaration==data_type,"E_CAPABILITY","callback grant cannot change type");return;
    }
    need(p_->grants.size()<1024,"E_RESOURCE","callback grant limit");
    p_->grants.emplace(std::move(capability),std::move(grant));
}
bool EventBridge::granted(std::string_view cap)const{
    std::lock_guard g(p_->lock);return !p_->closed&&p_->grants.contains(cap);
}
CallbackTicket EventBridge::issue(uint64_t context,uint64_t revision,std::string_view capability,
                                  int64_t now,int64_t ttl,int64_t delay,std::chrono::milliseconds wall_ttl){
    need(context&&revision&&now>=0&&ttl>0&&delay>=0&&delay<=ttl&&ttl<=INT64_MAX-now,
         "E_CALLBACK_TTL","invalid callback authority deadline");
    need(wall_ttl.count()>0&&wall_ttl<=std::chrono::hours(24),"E_CALLBACK_TTL","wall callback authority deadline out of range");
    std::lock_guard g(p_->lock);
    auto grant=p_->grants.find(capability);
    need(!p_->closed&&grant!=p_->grants.end(),"E_FFI_DENIED","callback capability is not granted");
    // Bound the mailbox, including anti-duplicate tombstones. Old terminal
    // tickets may be forgotten (future delivery becomes unknown, never valid).
    for(auto it=p_->entries.begin();p_->entries.size()>=p_->capacity&&it!=p_->entries.end();)
        if(p_->terminal(it->second.state))it=p_->entries.erase(it);else ++it;
    need(p_->entries.size()<p_->capacity,"E_RESOURCE","callback ticket capacity exhausted");
    CallbackTicket ticket;
    bool unique=false;
    for(unsigned attempt=0;attempt<128&&!unique;++attempt){
        ticket.token={p_->random64(),p_->random64()};
        unique=(ticket.token.hi||ticket.token.lo)&&!p_->entries.contains(key(ticket.token));
    }
    need(unique,"E_RESOURCE","could not mint unique callback ticket");
    ticket.context=context;ticket.revision=revision;ticket.event=std::string(callback_prefix)+std::string(capability);
    p_->entries.emplace(key(ticket.token),Impl::Entry{ticket,now+delay,now+ttl,Clock::now()+wall_ttl,
                                                     grant->second,Impl::State::Open,{}});
    ++p_->count["issued"];return ticket;
}
int EventBridge::receive(const BindEventEnvelope& event) noexcept {
    try{
        std::shared_ptr<const Impl::Grant> grant;
        auto validate=[&](Impl::Entry& e)->int{
            if(e.state==Impl::State::Revoked)return p_->ack("revoked",BEC_REVOKED);
            if(e.state==Impl::State::Expired)return p_->ack("expired",BEC_EXPIRED);
            if(p_->closed)return p_->ack("revoked",BEC_REVOKED);
            if(e.state!=Impl::State::Open)return p_->ack("duplicate",BEC_DUPLICATE);
            if(Clock::now()>e.wall_deadline){p_->finish(e,Impl::State::Expired);return p_->ack("expired",BEC_EXPIRED);}
            if(!event.event||event.event_size!=e.ticket.event.size()||
               event.context!=e.ticket.context||event.revision!=e.ticket.revision||
               std::string_view(event.event,event.event_size)!=e.ticket.event)
                return p_->ack("wrong_identity",BEC_E_IDENTITY);
            return BEC_ACCEPTED;
        };
        {
            std::lock_guard g(p_->lock);
            auto i=p_->entries.find(key(event.token));
            if(i==p_->entries.end())return p_->ack("unknown",BEC_DENIED);
            int status=validate(i->second);if(status!=BEC_ACCEPTED)return status;
            if(!event.json||event.json_size==0||event.json_size>65536)return p_->ack("wrong_type",BEC_E_TYPE);
            grant=i->second.grant;
        }
        Value value;
        try{
            auto input=std::string_view(reinterpret_cast<const char*>(event.json),event.json_size);
            value=from_json(parse(input));TypeBindings vars;
            if(!matches_type(value,grant->type,vars,p_->type_heap))throw Error("E_CALLBACK_TYPE","payload type mismatch");
        }catch(const Error&){std::lock_guard g(p_->lock);return p_->ack("wrong_type",BEC_E_TYPE);}
        // Re-check one-shot state under the same lock used by cancellation.
        // Concurrent callers cannot both succeed. Queue before publication.
        std::lock_guard g(p_->lock);
        auto i=p_->entries.find(key(event.token));
        if(i==p_->entries.end())return p_->ack("unknown",BEC_DENIED);
        int status=validate(i->second);if(status!=BEC_ACCEPTED)return status;
        p_->queued.push_back(i->first);
        i->second.payload=std::move(value);i->second.state=Impl::State::Queued;
        p_->hint.store(true,std::memory_order_release);
        return p_->ack("accepted",BEC_ACCEPTED);
    }catch(...){return BEC_RESOURCE;}
}
int EventBridge::c_sink(void* user,const BindEventEnvelope* e)noexcept{
    if(!user||!e)return BEC_DENIED;
    return static_cast<EventBridge*>(user)->receive(*e);
}
bool EventBridge::pending()const noexcept{return p_->hint.load(std::memory_order_acquire);}
std::vector<CallbackDelivery> EventBridge::take_pending(){
    std::lock_guard g(p_->lock);std::vector<CallbackDelivery> out;
    out.reserve(p_->queued.size());
    for(const auto& k:p_->queued)if(auto i=p_->entries.find(k);i!=p_->entries.end()&&i->second.state==Impl::State::Queued){
        const auto& e=i->second;out.push_back({e.ticket,e.due,e.deadline});
    }
    for(const auto& item:out)p_->entries.at(key(item.ticket.token)).state=Impl::State::Scheduled;
    p_->queued.clear();p_->hint.store(false,std::memory_order_release);return out;
}
std::optional<Value> EventBridge::deliver(BindEventToken token,uint64_t context,uint64_t revision,
                                          std::string_view event,int64_t now,bool active){
    std::lock_guard g(p_->lock);
    auto i=p_->entries.find(key(token));if(i==p_->entries.end())return {};
    auto& e=i->second;
    if(e.state!=Impl::State::Scheduled)return {};
    if(!active||p_->closed||context!=e.ticket.context||revision!=e.ticket.revision||event!=e.ticket.event){
        p_->finish(e,Impl::State::Revoked);++p_->count["dropped"];return {};
    }
    if(now<e.due||now>e.deadline||Clock::now()>e.wall_deadline){
        p_->finish(e,Impl::State::Expired);++p_->count["expired"];return {};
    }
    auto result=std::move(e.payload);p_->finish(e,Impl::State::Delivered);++p_->count["delivered"];return result;
}
void EventBridge::revoke_context(uint64_t context){
    std::lock_guard g(p_->lock);
    for(auto& [_,e]:p_->entries)if(e.ticket.context==context&&!p_->terminal(e.state)){
        if(e.payload)++p_->count["dropped"];
        p_->finish(e,Impl::State::Revoked);++p_->count["revocations"];
    }
    std::erase_if(p_->queued,[&](const auto& k){auto i=p_->entries.find(k);return i==p_->entries.end()||i->second.state!=Impl::State::Queued;});
    p_->hint.store(!p_->queued.empty(),std::memory_order_release);
}
void EventBridge::revoke(BindEventToken token){
    std::lock_guard g(p_->lock);
    auto i=p_->entries.find(key(token));if(i==p_->entries.end()||p_->terminal(i->second.state))return;
    if(i->second.payload)++p_->count["dropped"];
    p_->finish(i->second,Impl::State::Revoked);++p_->count["revocations"];
    std::erase(p_->queued,key(token));p_->hint.store(!p_->queued.empty(),std::memory_order_release);
}
void EventBridge::advance(int64_t now){
    std::lock_guard g(p_->lock);auto wall=Clock::now();
    for(auto& [_,e]:p_->entries)if(!p_->terminal(e.state)&&(now>e.deadline||wall>e.wall_deadline)){
        if(e.payload)++p_->count["dropped"];
        p_->finish(e,Impl::State::Expired);++p_->count["expired"];
    }
    std::erase_if(p_->queued,[&](const auto& k){auto i=p_->entries.find(k);return i==p_->entries.end()||i->second.state!=Impl::State::Queued;});
    p_->hint.store(!p_->queued.empty(),std::memory_order_release);
}
void EventBridge::close()noexcept{
    try{std::lock_guard g(p_->lock);p_->closed=true;
        for(auto& [_,e]:p_->entries)if(!p_->terminal(e.state)){p_->finish(e,Impl::State::Revoked);++p_->count["revocations"];}
        p_->queued.clear();p_->hint.store(false,std::memory_order_release);
    }catch(...){ }
}
Json EventBridge::stats()const{
    std::lock_guard g(p_->lock);Json::Object out;
    for(auto k:{"issued","accepted","delivered","duplicate","wrong_identity","wrong_type","expired",
                "revoked","unknown","dropped","revocations"}){
        auto i=p_->count.find(k);out.emplace(k,int64_t(i==p_->count.end()?0:i->second));
    }
    size_t live=0,pending=0;
    for(auto& [_,e]:p_->entries)if(!p_->terminal(e.state)){++live;if(e.payload)++pending;}
    out.emplace("live",int64_t(live));out.emplace("pending",int64_t(pending));return out;
}
bool is_builtin_callback_import(const Import& i){return i.package=="BindEvent";}
void check_builtin_callback_import(const Import& i){
    need(i.package=="BindEvent"&&i.version=="1"&&i.operation=="request_i64"&&i.abi=="bind-c-v1"&&
         i.ports==std::vector<std::string>{"input"}&&i.param_types==std::vector<Json>{Json("i64")}&&
         i.returns==Json("bool"),"E_FFI_SIGNATURE","callback request import signature mismatch");
}
void grant_builtin_callback(Scheduler& scheduler){scheduler.callback_bridge()->grant(std::string(builtin_callback_id),Json("i64"));}
} // namespace bind::sched
