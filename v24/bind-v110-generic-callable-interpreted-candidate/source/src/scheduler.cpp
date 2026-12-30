#include "scheduler.hpp"
#include "managed_gc.hpp"
#include "runtime_trace.hpp"
#include <algorithm>
#include <limits>

namespace bind::sched {
namespace {
[[noreturn]] void fail(std::string code,std::string message){throw Error(std::move(code),std::move(message));}
void need(bool ok,std::string code,std::string message){if(!ok)fail(std::move(code),std::move(message));}
// Scoped only to *host callback transactions*. The language scheduler may
// interleave multiple explicit begin/try_commit VMs on the same native thread,
// so it must never inherit a global implicit transaction across dispatches.
thread_local CellTransaction* callback_tx=nullptr;
thread_local CellStore* callback_store=nullptr;
std::optional<SteadyDeadline> deadline_for(std::optional<SteadyDuration> duration){
    if(!duration)return {};
    auto now=std::chrono::steady_clock::now();
    need(*duration>=SteadyDuration::zero()&&*duration<=SteadyDeadline::max()-now,"E_INPUT","invalid finite timeout");
    return now+*duration;
}
Json versions(const std::map<std::string,uint64_t,std::less<>>& m){Json::Object obj;for(auto& [k,v]:m){need(v<=uint64_t(INT64_MAX),"E_OVERFLOW","cell version overflow");obj.emplace(k,Json(int64_t(v)));}return obj;}
}
bool CancelToken::cancel(std::string r){std::lock_guard l(gate_);if(cancelled_.load(std::memory_order_relaxed))return false;reason_=std::move(r);cancelled_.store(true,std::memory_order_release);return true;}
std::string CancelToken::reason() const{std::lock_guard l(gate_);return reason_;}
void CancelToken::check() const{if(cancelled()){auto r=reason();fail(r=="timed_out"?"E_TIMEOUT":"E_CANCELLED",r);}}
Json CommitReceipt::json() const{return Json::Object{{"committed",committed},{"attempts",int64_t(attempts)},{"reads",versions(reads)},{"writes",versions(writes)}};}
std::shared_ptr<CellStore::Cell> CellStore::lookup(std::string_view key) const{
    need(!key.empty(),"E_CELL","empty cell ID");std::shared_lock lock(registry_);auto it=cells_.find(key);
    if(it==cells_.end()) fail("E_CELL","unknown cell: "+std::string(key));
    return it->second;
}
void CellStore::create(std::string key,Value initial){
    need(!callback_tx,"E_TRANSACTION","cell creation inside callback transaction is unsupported");
    need(!key.empty(),"E_CELL","empty cell ID");auto c=std::make_shared<Cell>(std::move(initial));std::unique_lock lock(registry_);
    need(cells_.emplace(std::move(key),std::move(c)).second,"E_CELL","duplicate cell ID");
}
std::pair<uint64_t,Value> CellStore::read_version(std::string_view key) const{
    need(!callback_tx,"E_TRANSACTION","external version observation inside callback transaction");
    auto c=lookup(key);std::lock_guard lock(c->mutex);return {c->version,*c->value};
}
Value CellStore::read(std::string_view key) const{
    if(callback_tx){need(callback_store==this,"E_REENTRY","cross-store access inside callback transaction");return callback_tx->read(key);}
    return read_version(key).second;
}
std::vector<Value> CellStore::roots()const{return roots_limited(std::numeric_limits<size_t>::max());}
std::vector<Value> CellStore::roots_limited(size_t max_values) const{
    need(!callback_tx,"E_TRANSACTION","roots require a quiescent transaction boundary");
    std::vector<std::shared_ptr<Cell>> cells;{std::shared_lock lock(registry_);
        need(cells_.size()<=max_values,"E_RESOURCE","managed GC CellStore root budget exhausted");cells.reserve(cells_.size());for(auto& [_,c]:cells_)cells.push_back(c);}
    std::vector<Value> roots;roots.reserve(cells.size());for(auto& c:cells){std::lock_guard lock(c->mutex);roots.push_back(*c->value);}return roots;
}
CellTransaction CellStore::begin(std::shared_ptr<CancelToken> t){
    need(!callback_tx,"E_REENTRY","explicit begin inside callback transaction is unsupported; use nested transaction");
    return CellTransaction(*this,t?std::move(t):std::make_shared<CancelToken>());
}
struct CellView::Session {
    const std::thread::id owner=std::this_thread::get_id();
    CellTransaction* tx;
    explicit Session(CellTransaction& t):tx(&t){}
};
CellTransaction& CellView::access() const{
    // Cross-thread calls do not inspect mutable tx pointer. Owner thread
    // alone revokes it at the callback boundary.
    need(bool(session_)&&session_->owner==std::this_thread::get_id(),"E_TRANSACTION","callback view used on different thread");
    need(session_->tx&&callback_tx==session_->tx,"E_TRANSACTION","closed callback transaction view");
    return *session_->tx;
}
Value CellView::read(std::string_view key) const{return access().read(key);}
void CellView::write(std::string_view key,Value value) const{access().write(key,std::move(value));}
CallbackCommit CellStore::transaction(CellCallback body,std::shared_ptr<CancelToken> token,uint64_t max_retries,std::optional<SteadyDuration> timeout){
    need(bool(body)&&max_retries>0&&max_retries<=uint64_t(INT64_MAX),"E_INPUT","expected callback and positive retry bound");
    if(callback_tx){
        auto& tx=*callback_tx;
        need(callback_store==this&&(!token||token==tx.token_)&&!timeout,"E_REENTRY","nested transaction must share outer store, token and deadline");
        tx.check();
        // Snapshot only pending writes: a nested read (including a read that
        // subsequently throws) may have influenced outer control flow. Keep
        // its observed base version and read-set dependency on rollback.
        auto prior=tx.writes_;
        auto session=std::make_shared<CellView::Session>(tx);CellView view(session);
        try{
            auto value=body(view);tx.check();session->tx=nullptr;
            return CallbackCommit{CommitReceipt{false,0,{},{}},std::move(value)};
        }catch(...){session->tx=nullptr;tx.writes_.swap(prior);throw;}
    }
    if(!token)token=std::make_shared<CancelToken>();
    auto deadline=deadline_for(timeout);
    for(uint64_t attempt=1;attempt<=max_retries;++attempt){
        CellTransaction tx(*this,token,deadline);tx.check();
        auto session=std::make_shared<CellView::Session>(tx);CellView view(session);
        Value value;
        callback_tx=&tx;callback_store=this;
        try{value=body(view);tx.check();}
        catch(...){session->tx=nullptr;callback_tx=nullptr;callback_store=nullptr;tx.abort();throw;}
        session->tx=nullptr;callback_tx=nullptr;callback_store=nullptr;
        auto receipt=tx.try_commit(attempt);
        if(receipt)return CallbackCommit{std::move(*receipt),std::move(value)};
        token->check();
        if(deadline&&std::chrono::steady_clock::now()>=*deadline)fail("E_TIMEOUT","transaction deadline expired");
        // No cell/token locks retained during retry backoff.
        auto delay=std::chrono::microseconds(std::min<uint64_t>(1000,10u<<(std::min<uint64_t>(attempt-1,7))));
        if(deadline){auto remaining=*deadline-std::chrono::steady_clock::now();if(remaining<=SteadyDuration::zero())fail("E_TIMEOUT","transaction deadline expired");std::this_thread::sleep_for(std::min<SteadyDuration>(delay,remaining));}
        else std::this_thread::sleep_for(delay);
    }
    fail("E_CONFLICT","transaction retry limit exhausted");
}
CellTransaction::CellTransaction(CellStore& s,std::shared_ptr<CancelToken> t,std::optional<SteadyDeadline> deadline):store_(&s),token_(std::move(t)),owner_(std::this_thread::get_id()),deadline_(deadline){}
CellTransaction::CellTransaction(CellTransaction&& o) noexcept:
    store_(o.store_),token_(std::move(o.token_)),owner_(o.owner_),snapshots_(std::move(o.snapshots_)),writes_(std::move(o.writes_)),reads_(std::move(o.reads_)),active_(o.active_),sealed_(o.sealed_),deadline_(o.deadline_){o.active_=false;}
CellTransaction& CellTransaction::operator=(CellTransaction&& o) noexcept{
    if(this!=&o){store_=o.store_;token_=std::move(o.token_);owner_=o.owner_;snapshots_=std::move(o.snapshots_);writes_=std::move(o.writes_);reads_=std::move(o.reads_);active_=o.active_;sealed_=o.sealed_;deadline_=o.deadline_;o.active_=false;}return *this;
}
void CellTransaction::check() const{
    need(active_&&owner_==std::this_thread::get_id(),"E_TRANSACTION","closed or cross-thread transaction");
    need(!callback_tx||callback_tx==this,"E_REENTRY","explicit foreign transaction inside callback");
    token_->check();
    if(deadline_&&std::chrono::steady_clock::now()>=*deadline_)fail("E_TIMEOUT","transaction deadline expired");
}
CellTransaction::Snapshot& CellTransaction::touch(std::string_view key){
    check();auto it=snapshots_.find(key);if(it!=snapshots_.end())return it->second;
    auto c=store_->lookup(key);uint64_t v;std::shared_ptr<const Value> p;
    // Each cell has an immutable published value. Capture pointer and version
    // together; readers of disjoint keys never contend on a global data lock.
    {
        std::unique_lock lock(c->mutex,std::defer_lock);
        while(!lock.try_lock()){check();std::this_thread::sleep_for(std::chrono::microseconds(20));}
        v=c->version;p=c->value;
    }
    return snapshots_.emplace(std::string(key),Snapshot{std::move(c),v,std::move(p)}).first->second;
}
Value CellTransaction::read(std::string_view key){need(!sealed_,"E_TRANSACTION","guarded transaction observations are sealed");auto& s=touch(key);reads_.insert(std::string(key));auto w=writes_.find(key);return w==writes_.end()?*s.value:*w->second;}
void CellTransaction::write(std::string_view key,Value value){need(!sealed_,"E_TRANSACTION","guarded transaction writes are sealed");touch(key);writes_[std::string(key)]=std::make_shared<const Value>(std::move(value));}
CommitObservations CellTransaction::seal_observations(const AtomicRegion& site,const std::set<std::string,std::less<>>& keys){
    check();need(!sealed_&&site.footprint_complete,"E_ATOMIC","guarded transaction lacks a known static CellID footprint");
    auto contains=[](const std::vector<std::string>& sorted,std::string_view key){return std::binary_search(sorted.begin(),sorted.end(),key);};
    for(const auto& key:reads_)need(contains(site.reads,key),"E_ATOMIC","actual read outside guarded atomic footprint: "+key);
    for(const auto& [key,_]:writes_)need(contains(site.writes,key),"E_ATOMIC","actual write outside guarded atomic footprint: "+key);
    CommitObservations observations;
    for(const auto& key:keys){
        need(contains(site.reads,key),"E_ATOMIC","constraint observation outside guarded read footprint: "+key);
        const auto& base=touch(key);reads_.insert(key);
        auto w=writes_.find(key);const bool written=w!=writes_.end();
        observations.emplace(key,CellObservation{base.version,*base.value,written?*w->second:*base.value,written});
    }
    sealed_=true;return observations;
}
CommitReceipt CellTransaction::prepare_publication(uint64_t attempt)const{
    check();need(!callback_tx,"E_REENTRY","cannot publish from inside callback transaction");need(attempt>0&&attempt<=uint64_t(INT64_MAX),"E_TRANSACTION","invalid attempt counter");
    // Preallocate receipt and publication metadata: nothing which can allocate
    // occurs after we commit the first of a multi-key update.
    CommitReceipt receipt{true,attempt,{},{}};
    for(auto& k:reads_)receipt.reads.emplace(k,snapshots_.at(k).version);
    for(auto& [k,v]:writes_){auto old=snapshots_.at(k).version;need(old<uint64_t(INT64_MAX),"E_OVERFLOW","cell version overflow");receipt.writes.emplace(k,old+1);}
    return receipt;
}
bool CellTransaction::finish_locked(const CommitReceipt* publication){
    check();need(!callback_tx,"E_REENTRY","cannot finish from inside callback transaction");
    std::vector<std::unique_lock<std::mutex>> locks;locks.reserve(snapshots_.size());
    for(auto& [k,s]:snapshots_){locks.emplace_back(s.cell->mutex,std::try_to_lock);if(!locks.back().owns_lock()){active_=false;return false;}}
    std::unique_lock gate(token_->gate_,std::try_to_lock);
    if(!gate.owns_lock()){active_=false;return false;}
    if(token_->cancelled_.load(std::memory_order_relaxed)){active_=false;fail(token_->reason_=="timed_out"?"E_TIMEOUT":"E_CANCELLED",token_->reason_);}
    if(deadline_&&std::chrono::steady_clock::now()>=*deadline_){active_=false;fail("E_TIMEOUT","transaction deadline expired");}
    for(auto& [k,s]:snapshots_)if(s.cell->version!=s.version){active_=false;return false;}
    if(publication){
        need(token_->commits_.load(std::memory_order_relaxed)<uint64_t(INT64_MAX),"E_OVERFLOW","commit count overflow");
        static_assert(std::is_nothrow_copy_assignable_v<std::shared_ptr<const Value>>,"commit must install immutable values without allocation");
        for(auto& [k,v]:writes_){auto& c=snapshots_.at(k).cell;c->value=v;c->version=publication->writes.at(k);}
        token_->commits_.fetch_add(1,std::memory_order_relaxed);
    }
    // Validation-only false attempt: same read/version/cancel barrier, no
    // write installation or successful-commit accounting whatsoever.
    active_=false;return true;
}
std::optional<CommitReceipt> CellTransaction::try_commit(uint64_t attempt){
    need(!sealed_,"E_TRANSACTION","guarded publication requires verified scheduler verdict");
    auto receipt=prepare_publication(attempt);if(!finish_locked(&receipt))return std::nullopt;return receipt;
}
std::optional<CommitReceipt> CellTransaction::commit_prepared(CommitReceipt receipt){
    need(sealed_&&receipt.committed&&receipt.attempts>0&&receipt.reads.size()==reads_.size()&&receipt.writes.size()==writes_.size(),
         "E_TRANSACTION","invalid prepared guarded publication");
    for(const auto& key:reads_)need(receipt.reads.contains(key)&&receipt.reads.at(key)==snapshots_.at(key).version,
                                    "E_TRANSACTION","guarded publication read evidence mismatch");
    for(const auto& [key,_]:writes_)need(receipt.writes.contains(key)&&receipt.writes.at(key)==snapshots_.at(key).version+1,
                                         "E_TRANSACTION","guarded publication write evidence mismatch");
    if(!finish_locked(&receipt))return std::nullopt;
    return receipt;
}
bool CellTransaction::validate_and_abort(){
    need(sealed_,"E_TRANSACTION","guard rejection requires exact sealed observations");return finish_locked(nullptr);
}
uint64_t TaskContext::spawn(Function f){return group.admit(std::move(f),id);}
Json TaskOutcome::json() const{
    Json::Object o{{"task",int64_t(id)},{"status",status},{"value",value},{"commits",int64_t(commits)}};
    o.emplace("error",error.empty()?Json(nullptr):Json(Json::Object{{"code",error},{"message",message}}));return o;
}
ThreadGroup::ThreadGroup(size_t workers,size_t pending):capacity_(pending){
    need(workers>0&&workers<=256,"E_GROUP","invalid native worker count");
    try{for(size_t i=0;i<workers;++i)workers_.emplace_back([this]{worker();});}
    catch(...){ {std::lock_guard l(mutex_);stop_=true;}cv_.notify_all();for(auto& w:workers_)w.join();throw;}
}
uint64_t ThreadGroup::admit(TaskContext::Function f,uint64_t producer,uint64_t lease){
    need(bool(f),"E_GROUP","missing task body");std::lock_guard lock(mutex_);
    if(lease)need(producers_.contains(lease),"E_GROUP_CLOSED","producer lease is closed");
    if(producer){auto p=tasks_.find(producer);need(p!=tasks_.end()&&p->second->outcome.status=="running"&&p->second->outcome.thread==std::this_thread::get_id(),"E_GROUP_CLOSED","inactive running producer");}
    if(sealed_)need(producer||lease,"E_GROUP_CLOSED","external producer sealed");
    // Active and pending count admission under one lock (no seal/join race).
    auto outstanding=tasks_.size()-terminal_;
    need(outstanding<workers_.size()||outstanding-workers_.size()<capacity_,"E_BACKPRESSURE","native pending queue full");
    need(next_<=uint64_t(INT64_MAX),"E_RESOURCE","task identity exhausted");auto id=next_++;auto task=std::make_shared<Task>(id,std::move(f));
    tasks_.emplace(id,task);try{queue_.push_back(task);}catch(...){tasks_.erase(id);throw;}cv_.notify_all();return id;
}
void ThreadGroup::worker(){
    for(;;){std::shared_ptr<Task> task;{
        std::unique_lock lock(mutex_);cv_.wait(lock,[&]{return stop_||!queue_.empty();});if(stop_&&queue_.empty())return;
        task=queue_.front();queue_.pop_front();task->outcome.status="running";task->outcome.thread=std::this_thread::get_id();running_.insert(task->outcome.thread);++active_;peak_=std::max(peak_,active_);}
        TaskOutcome out;out.id=task->id;out.thread=std::this_thread::get_id();
        try{task->token->check();TaskContext context{task->id,*task->token,task->token,*this};out.value=task->fn(context);out.status="returned";}
        catch(const Error& e){out.status=e.code=="E_CANCELLED"?"cancelled":e.code=="E_TIMEOUT"?"timed_out":"error";out.error=e.code;out.message=e.what();}
        catch(const std::exception& e){out.status="error";out.error="E_RUNTIME";out.message=e.what();}
        catch(...){out.status="error";out.error="E_RUNTIME";out.message="unknown native task exception";}
        {
            std::lock_guard lock(mutex_);std::lock_guard gate(task->token->gate_);
            out.commits=task->token->commits_.load(std::memory_order_relaxed);
            // Cancellation published before terminal admission wins for
            // uncommitted work; a completed actual commit is not undone.
            if(out.status=="returned"&&task->token->cancelled_.load(std::memory_order_relaxed)&&out.commits==0){
                out.status=task->token->reason_=="timed_out"?"timed_out":"cancelled";out.error=out.status=="timed_out"?"E_TIMEOUT":"E_CANCELLED";out.message=task->token->reason_;out.value=Json();
            }
            task->outcome=std::move(out);running_.erase(std::this_thread::get_id());--active_;++terminal_;
        }cv_.notify_all();
    }
}
bool ThreadGroup::cancel(uint64_t id,std::string reason){
    std::lock_guard lock(mutex_);auto it=tasks_.find(id);need(it!=tasks_.end(),"E_GROUP","foreign task ID");auto task=it->second;
    if(task->outcome.status!="running"&&task->outcome.status!="pending")return false;
    return task->token->cancel(std::move(reason));
}
void ThreadGroup::seal(){{std::lock_guard l(mutex_);sealed_=true;}cv_.notify_all();}
ThreadGroup::ProducerLease ThreadGroup::reserve_producer(){
    std::lock_guard lock(mutex_);need(!sealed_,"E_GROUP_CLOSED","cannot reserve producer after seal");
    need(next_producer_<=uint64_t(INT64_MAX),"E_RESOURCE","producer identity exhausted");auto id=next_producer_++;producers_.insert(id);return ProducerLease(*this,id);
}
ThreadGroup::ProducerLease::ProducerLease(ProducerLease&& other) noexcept:group_(other.group_.exchange(nullptr,std::memory_order_acq_rel)),identity_(other.identity_){}
ThreadGroup::ProducerLease& ThreadGroup::ProducerLease::operator=(ProducerLease&& other) noexcept{
    if(this!=&other){close();identity_=other.identity_;group_.store(other.group_.exchange(nullptr,std::memory_order_acq_rel),std::memory_order_release);}return *this;
}
void ThreadGroup::release_producer(uint64_t id) noexcept{{std::lock_guard lock(mutex_);producers_.erase(id);}cv_.notify_all();}
void ThreadGroup::ProducerLease::close() noexcept{if(auto* g=group_.exchange(nullptr,std::memory_order_acq_rel))g->release_producer(identity_);}
uint64_t ThreadGroup::ProducerLease::submit(TaskContext::Function task){auto* g=group_.load(std::memory_order_acquire);need(g,"E_GROUP_CLOSED","producer lease is closed");return g->admit(std::move(task),0,identity_);}
std::vector<TaskOutcome> ThreadGroup::join_impl(std::optional<SteadyDeadline> deadline){
    std::unique_lock lock(mutex_);
    need(!running_.contains(std::this_thread::get_id()),"E_REENTRY","a task cannot wait for its own group");
    if(deadline){if(!cv_.wait_until(lock,*deadline,[&]{return done();}))fail("E_TIMEOUT","task group still has open producers or nonterminal work");}
    else cv_.wait(lock,[&]{return done();});
    std::vector<TaskOutcome> out;out.reserve(tasks_.size());for(auto& [id,t]:tasks_)out.push_back(t->outcome);return out;
}
std::vector<TaskOutcome> ThreadGroup::join(){return join_impl({});}
std::vector<TaskOutcome> ThreadGroup::join(SteadyDuration duration){return join_impl(deadline_for(duration));}
size_t ThreadGroup::peak_active() const{std::lock_guard l(mutex_);return peak_;}
size_t ThreadGroup::task_count() const{std::lock_guard l(mutex_);return tasks_.size();}
ThreadGroup::~ThreadGroup(){seal();{std::unique_lock l(mutex_);cv_.wait(l,[&]{return done();});stop_=true;}cv_.notify_all();for(auto& w:workers_)if(w.joinable())w.join();}
void ReceiptLedger::register_intent(std::string id,Intent intent,bool active){
    need(active,"E_EXPIRED","inactive context cannot initiate external intent");
    need(!id.empty()&&!intent.key.empty()&&!intent.endpoint.empty()&&intent.context,"E_EVENT","missing external identity");
    auto it=intents_.find(id);if(it!=intents_.end()){
        auto& x=it->second;need(x.key==intent.key&&x.endpoint==intent.endpoint&&x.payload==intent.payload&&x.context==intent.context&&x.allow_expired==intent.allow_expired,"E_EVENT","intent identity collision");return;
    }
    auto op=operations_.find(intent.key);if(op!=operations_.end()){
        need(op->second.endpoint==intent.endpoint&&op->second.payload==intent.payload,"E_EVENT","operation key changed payload");
        need(op->second.status=="unknown","E_EVENT","settled operation cannot dispatch again");
    }else operations_.emplace(intent.key,Operation{"unknown",{},intent.payload,intent.endpoint});
    intents_.emplace(std::move(id),std::move(intent));
}
ReceiptLedger::Observation ReceiptLedger::observe(std::string_view id,const Receipt& r,bool active,bool expired){
    need(!r.id.empty(),"E_EVENT","missing receipt identity");auto i=intents_.find(id);if(i==intents_.end())return {false,false,"unknown"};
    auto& intent=i->second;auto& op=operations_.at(intent.key);
    auto known=deliveries_.find(r.id);
    if(known!=deliveries_.end()){
        auto& x=known->second;need(x.key==r.key&&x.endpoint==r.endpoint&&x.payload==r.payload&&x.terminal==r.terminal&&x.success==r.success,"E_EVENT","receipt identity collision");return {false,true,op.status};
    }
    deliveries_.emplace(r.id,r);
    if(r.key!=intent.key||r.endpoint!=intent.endpoint||r.payload!=intent.payload)return {false,false,op.status};
    // Closed/expired waiters cannot be resumed by a failure. The evidence is
    // retained but ignored by execution. A trusted explicitly subscribed late
    // success can settle the operation; it is not another external action.
    if(!active&&!(expired&&intent.allow_expired&&r.terminal&&r.success))return {false,false,op.status};
    if(r.terminal){std::string s=r.success?"confirmed":"failed";
        if(op.status=="unknown"){op.status=s;op.receipt=r.id;}
        else if(op.status!=s||op.receipt!=r.id)op.status="conflict";
    }
    return {true,false,op.status};
}
std::string ReceiptLedger::status(std::string_view key) const{auto it=operations_.find(key);return it==operations_.end()?"unknown":it->second.status;}
} // namespace bind::sched

#include <queue>
#include <tuple>

namespace bind::sched {
namespace {
uint64_t positive_id(const Value& v,const char* label){need(v.kind()==ValueKind::I64&&v.as_i64()>0,"E_TYPE",std::string("invalid ")+label);return uint64_t(v.as_i64());}
int64_t nonnegative(const Value& v,const char* label){need(v.kind()==ValueKind::I64&&v.as_i64()>=0,"E_TYPE",std::string("invalid ")+label);return v.as_i64();}
std::string text_value(const Value& v){need(v.kind()==ValueKind::Text&&!v.as_text().empty(),"E_TYPE","invalid text key");return v.as_text();}
Value wait_value(bool event,Value value={}){return Value::record({{"status",Value::text(event?"event":"timeout")},{"value",std::move(value)}});}
Value id_value(uint64_t id){need(id<=uint64_t(INT64_MAX),"E_RESOURCE","context identity overflow");return Value::i64(int64_t(id));}
Value commit_value(const Pause& p,const CommitReceipt& r){auto obj=r.json().as_object();obj.emplace("context",Json(int64_t(p.context)));obj.emplace("version",Json(int64_t(p.version)));return from_json(Json(std::move(obj)));}
Json trace_commit(const CommitReceipt& r){
    auto outline=[](const auto& versions_){Json::Object first;for(const auto& [key,version]:versions_){if(first.size()>=8)break;if(key.size()<=128)first.emplace(key,int64_t(version));}
        auto complete=first.size()==versions_.size();return Json::Object{{"count",int64_t(versions_.size())},{"versions",std::move(first)},{"complete",complete}};};
    return Json::Object{{"committed",r.committed},{"attempts",int64_t(r.attempts)},{"reads",outline(r.reads)},{"writes",outline(r.writes)}};
}
Value outcome_value(VM& vm,int64_t now,const std::vector<Value>& commits,std::string canceled_reason={}){
    auto state=vm.state();std::string status=state==VMState::Returned?"returned":state==VMState::Cancelled?(canceled_reason=="timed_out"?"timed_out":"cancelled"):"error";
    Value error;if(vm.trap()){auto& t=*vm.trap();error=Value::record({{"code",Value::text(t.code)},{"message",Value::text(t.what())}});if(t.code=="E_TIMEOUT")status="timed_out";if(t.code=="E_CANCELLED"&&status=="error")status="cancelled";}
    Value::List exits;for(auto& s:vm.exits())exits.push_back(Value::text(s));
    return Value::record({{"context",id_value(vm.root_context())},{"version",id_value(vm.root_revision())},
        {"status",Value::text(status)},{"reason",state==VMState::Returned?Value::text(vm.exit_reason()):Value{}},
        {"value",state==VMState::Returned?vm.raw_value():Value{}},{"error",std::move(error)},
        {"time",Value::i64(now)},{"exits",Value::list(std::move(exits))},{"commits",Value::list(commits)}});
}
int64_t due_time(int64_t now,int64_t delay){need(delay>=0&&delay<=INT64_MAX-now,"E_EVENT","invalid virtual deadline");return now+delay;}
}

struct Scheduler::Impl {
    struct Task {
        uint64_t id=0,parent=0,tree=0,group=0;
        std::unique_ptr<VM> vm;
        std::shared_ptr<CancelToken> token=std::make_shared<CancelToken>();
        std::set<uint64_t> aliases,children;
        bool admitted=false,queued=false,waiting=false,closing=false;
        std::string event_name;
        uint64_t wait_context=0,generation=0,join=0;
        std::unique_ptr<CellTransaction> tx;
        std::optional<VM::Checkpoint> checkpoint;
        uint64_t attempts=0;
        std::vector<Value> commits;
        std::string canceled_reason;
    };
    struct Group {
        uint64_t id=0,owner_context=0,owner_task=0;
        size_t limit=0,capacity=0;
        bool sealed=false,closing=false;
        std::vector<uint64_t> tasks;
        std::set<uint64_t> members,active,pending_ids,waiters;
        std::deque<uint64_t> pending;
        std::map<uint64_t,Value> rows;
    };
    enum class EventKind { Message,Timeout,Cancel,Expire,Callback };
    struct Event {
        int64_t due;int priority;uint64_t seq;
        EventKind kind;uint64_t context;std::string name;Value value;uint64_t generation=0;bool allow_expired=false;
        BindEventToken callback{};uint64_t callback_revision=0;
    };
    struct BufferedMessage {std::string name;Value value;uint64_t event_id;};
    struct Later {bool operator()(const Event& a,const Event& b)const{return std::tie(a.due,a.priority,a.seq)>std::tie(b.due,b.priority,b.seq);}};
    std::shared_ptr<const Program> program;
    uint64_t revision;
    Limits limits;
    bool owns_heap,heap_exposed=false;
    std::shared_ptr<Heap> heap;
    std::unique_ptr<ManagedGc> managed_gc;
    CellStore cells;
    NativeResolver native;
    std::shared_ptr<HostRegistry> hosts;
    std::shared_ptr<RuntimeTrace> trace;
    std::shared_ptr<const NativeV5Admission> native_trace_plan;
    std::shared_ptr<EventBridge> bridge;
    std::optional<Json> callback_failure;
    uint64_t quantum=1,native_regions=0,max_native_region_ticks=0;
    std::map<uint64_t,uint64_t> tree_steps;
    uint64_t next_context=1,next_group=1,next_event=0,total_steps=0;
    int64_t time=0;
    std::map<uint64_t,std::unique_ptr<Task>> tasks;
    std::map<uint64_t,uint64_t> aliases;
    std::set<uint64_t> expired;
    std::map<uint64_t,std::deque<BufferedMessage>> inboxes;
    std::map<uint64_t,Group> groups;
    std::deque<uint64_t> ready;
    struct ScheduledEvents:std::priority_queue<Event,std::vector<Event>,Later>{
        const std::vector<Event>& gc_entries()const noexcept{return this->c;}
    };
    ScheduledEvents scheduled;
    std::map<uint64_t,Value> outcomes,results;
    std::map<uint64_t,Json> constraint_reports;
    std::vector<Value> event_log,late_log,commits;
    size_t peak_active=0,peak_pending=0,peak_contexts=0;
    uint64_t spawns=0;

    Impl(std::shared_ptr<const Program> p,Limits l,std::shared_ptr<Heap> h,uint64_t v,
         NativeResolver resolver,uint64_t q,std::shared_ptr<HostRegistry> registry)
        :program(std::move(p)),revision(v),limits(l),owns_heap(!h),heap(h?std::move(h):std::make_shared<Heap>()),
         native(std::move(resolver)),hosts(std::move(registry)),quantum(q){
        need(bool(program)&&revision>0&&revision<=uint64_t(INT64_MAX),"E_VERSION","invalid native scheduler version");
        need(quantum>0&&quantum<=uint64_t(INT64_MAX),"E_BUDGET","invalid scheduling quantum");
    }
    bool active_transaction(size_t cap)const{
        need(tasks.size()<=cap,"E_RESOURCE","managed GC task scan budget exhausted");
        return std::any_of(tasks.begin(),tasks.end(),[](const auto& row){return bool(row.second->tx);});
    }
    GcRoots all_roots(size_t cap)const{
        GcRoots roots(cap);roots.append(cells.roots_limited(roots.remaining()));
        for(const auto& [_,t]:tasks){
            roots.visit();t->vm->append_managed_roots(roots);
            if(t->checkpoint)t->vm->append_managed_roots(*t->checkpoint,roots);
            need(!t->tx,"E_ATOMIC","GC requires no active transaction");roots.append(t->commits);
        }
        for(const auto& [_,box]:inboxes){roots.visit();for(const auto& message:box)roots.push_back(message.value);}
        roots.check(scheduled.size());
        for(const auto& event:scheduled.gc_entries())roots.push_back(event.value);
        for(const auto& [_,g]:groups){roots.visit();for(const auto& [id,row]:g.rows){(void)id;roots.push_back(row);}}
        for(const auto& [_,v]:outcomes)roots.push_back(v);
        for(const auto& [_,v]:results)roots.push_back(v);
        roots.append(event_log);roots.append(late_log);roots.append(commits);return roots;
    }
    void before_managed_allocation(size_t upper,const std::vector<Value>& temporary){
        // Single Scheduler dispatch thread; current child is registered
        // and every other activation is suspended/quiescent at this point.
        // No collection if ANY transaction may own additional shadow roots.
        managed_gc->before_allocation(upper,[&](size_t cap){return heap_exposed||active_transaction(cap);},[&](size_t cap){
            auto roots=all_roots(cap);roots.append(temporary);return roots.take();
        });
    }
    uint64_t allocate_id(){need(next_context<=uint64_t(INT64_MAX),"E_RESOURCE","context ID exhausted");return next_context++;}
    Task* task(uint64_t id){auto it=tasks.find(id);return it==tasks.end()?nullptr:it->second.get();}
    Task* owner(uint64_t context){auto it=aliases.find(context);return it==aliases.end()?nullptr:task(it->second);}
    bool effective_active(Task& t){
        for(Task* current=&t;current;current=task(current->parent)){
            if(current->closing)return false;
            // Ask the actual frame stack, not the last published alias list:
            // a larger compiled quantum can enter/leave helpers before
            // returning to this scheduler.
            for(auto x:current->vm->active_contexts())if(expired.contains(x))return false;
        }return true;
    }
    void require_active(Task& t){need(effective_active(t),"E_EXPIRED","expired or closed context cannot initiate action");t.token->check();}
    void enqueue(Task& t){if(t.admitted&&!t.queued&&!t.waiting&&!t.closing){ready.push_back(t.id);t.queued=true;}}
    void resume(Task& t,Value v={}){t.waiting=false;t.wait_context=0;t.join=0;t.event_name.clear();t.vm->resume(std::move(v));enqueue(t);}
    template<class Fill>void trace_pause(std::string_view kind,Task& t,const Pause& p,Fill&& fill)noexcept{
        if(!trace)return;
        trace->program_event(p.program.get(),p.version,kind,[&](Json::Object& row){
            row.emplace("root_context",int64_t(t.id));row.emplace("tree_context",int64_t(t.tree));row.emplace("context",int64_t(p.context));
            row.emplace("task_context",int64_t(t.id));row.emplace("step",int64_t(t.vm->steps()));fill(row);
        });
    }
    // Actual scheduler dispatch to a known waiting VM. The same queue ID
    // crosses this boundary even if its typed Value projection is omitted.
    void resume_wait_event(Task& t,Value value,uint64_t id,uint64_t context,
                           std::string_view event,bool buffered,bool delivered){
        std::optional<uint64_t> revision_;
        if(trace&&t.vm->state()==VMState::Paused){
            const auto& p=t.vm->pause();revision_=p.version;
            trace_pause("event_resume_requested",t,p,[&](Json::Object& row){
                row.emplace("event_id",int64_t(id));row.emplace("event",std::string(event));
                row.emplace("target_context",int64_t(context));row.emplace("generation",int64_t(t.generation));
                row.emplace("buffered",buffered);row.emplace("delivery",delivered?"message":"timeout");
            });
        }
        resume(t,std::move(value));
        if(trace&&revision_)trace->event("event_resume_outcome",[&](Json::Object& row){
            row.emplace("event_id",int64_t(id));row.emplace("event",std::string(event));
            row.emplace("target_context",int64_t(context));row.emplace("context",int64_t(context));
            row.emplace("root_context",int64_t(t.id));row.emplace("task_context",int64_t(t.id));row.emplace("program_revision",int64_t(*revision_));
            row.emplace("generation",int64_t(t.generation));row.emplace("step",int64_t(t.vm->steps()));
            const auto state=t.vm->state();
            row.emplace("status",state==VMState::Ready?"ready":state==VMState::Failed?"failed":state==VMState::Cancelled?"cancelled":"other");
        });
    }
    static const char* event_kind_name(EventKind kind)noexcept{
        return kind==EventKind::Message?"message":kind==EventKind::Timeout?"timeout":
            kind==EventKind::Cancel?"cancel":kind==EventKind::Expire?"expire":"callback";
    }
    uint64_t allocate_event(){
        need(next_event<=uint64_t(INT64_MAX),"E_RESOURCE","scheduled event identity exhausted");
        return next_event++;
    }
    uint64_t push(EventKind kind,uint64_t cid,std::string name,Value v,int64_t delay,int priority,uint64_t generation=0,bool allow=false,bool simulated_input=false){
        const auto due=due_time(time,delay);
        const auto id=allocate_event();
        // Reserve the genuine queue ID before recording the intent. If
        // enqueue fails, no later successful event can reuse this ID.
        if(trace&&simulated_input)trace->event("simulated_input_requested",[&](Json::Object& row){
            row.emplace("event_id",int64_t(id));row.emplace("target_context",int64_t(cid));
            row.emplace("event",name);row.emplace("delay",delay);row.emplace("priority",priority);row.emplace("value",trace_value(v));
        });
        scheduled.push({due,priority,id,kind,cid,std::move(name),std::move(v),generation,allow});
        // This is an actual successful enqueue, not a requested delivery.
        // Do not copy the Value/name solely to produce a diagnostic.
        if(trace)trace->event("scheduled_event_enqueued",[&](Json::Object& row){
            row.emplace("event_id",int64_t(id));row.emplace("event_kind",event_kind_name(kind));
            row.emplace("target_context",int64_t(cid));row.emplace("due",due);
            row.emplace("priority",priority);row.emplace("generation",int64_t(generation));
        });
        return id;
    }
    uint64_t spawn(std::shared_ptr<const Program> p,uint64_t version,std::string_view target,const Arguments& args,uint64_t parent=0,uint64_t group=0,bool admit=true,std::optional<Ref> closure={}){
        need(bool(p)&&version>0&&version<=uint64_t(INT64_MAX),"E_VERSION","invalid pinned version");
        if(managed_gc)need(p.get()==program.get()||managed_gc_eligible(*p),"E_TARGET_UNSUPPORTED","managed GC excludes foreign-effect child Program");
        if(native_trace_plan)
            need(trace&&trace->belongs_to(p.get(),version)&&p.get()==native_trace_plan->program().get()&&!closure,
                 "E_TARGET_UNSUPPORTED","native traced activation requires exact pinned Program/revision and no dynamic closure");
        auto t=std::make_unique<Task>();t->parent=parent;t->group=group;
        t->vm=std::make_unique<VM>(std::move(p),limits,heap,version,[this]{return allocate_id();},native,hosts);
        if(managed_gc)t->vm->set_owner_managed_gc([this](size_t upper,const std::vector<Value>& temp){before_managed_allocation(upper,temp);},
            [this]()noexcept{heap_exposed=true;});
        if(trace){trace->time(time);
            if(native_trace_plan)t->vm->set_verified_native_trace(trace,native_trace_plan);
            else t->vm->set_trace(trace);
        }
        if(closure)t->vm->start_closure(*closure,args);else t->vm->start(target,args);
        t->id=t->vm->root_context();t->tree=parent?task(parent)->tree:t->id;t->admitted=admit;
        uint64_t id=t->id;need(id!=0&&!tasks.contains(id),"E_RUNTIME","invalid VM root identity");
        if(parent)task(parent)->children.insert(id);
        auto& ref=*t;tasks.emplace(id,std::move(t));
        if(!parent)tree_steps.emplace(id,0);
        if(trace)trace->event("task_registered",[&](Json::Object& row){row.emplace("task_context",int64_t(id));
            row.emplace("root_context",int64_t(id));row.emplace("tree_context",int64_t(ref.tree));row.emplace("parent_task",parent?Json(int64_t(parent)):Json(nullptr));
            row.emplace("group",group?Json(int64_t(group)):Json(nullptr));row.emplace("program_revision",int64_t(version));row.emplace("admitted",admit);});
        ref.vm->set_action_guard([this,id](uint64_t){auto* current=task(id);
            need(current!=nullptr,"E_EXPIRED","activation no longer exists");require_active(*current);});
        refresh(ref);if(admit)enqueue(ref);return id;
    }
    void close_groups(uint64_t context,bool erase){
        std::vector<uint64_t> ids;for(auto& [id,g]:groups)if(g.owner_context==context){g.sealed=true;g.closing=true;ids.push_back(id);}
        for(uint64_t gid:ids){auto it=groups.find(gid);if(it==groups.end())continue;
            std::vector<uint64_t> children(it->second.members.begin(),it->second.members.end());
            for(auto cid:children)if(task(cid))cancel_tree(cid,"cancelled");
            if(groups.contains(gid)){maybe_join(groups.at(gid));if(erase)groups.erase(gid);}
        }
    }
    void refresh(Task& t){
        auto active=t.vm->active_contexts();std::set<uint64_t> next(active.begin(),active.end());
        for(auto cid:t.aliases)if(!next.contains(cid)){aliases.erase(cid);expired.erase(cid);inboxes.erase(cid);
            if(bridge)bridge->revoke_context(cid);
            close_groups(cid,true);}
        t.aliases=std::move(next);for(auto cid:t.aliases)aliases[cid]=t.id;peak_contexts=std::max(peak_contexts,aliases.size());
    }
    Group& group(uint64_t id){auto it=groups.find(id);if(it==groups.end())fail("E_GROUP","unknown task group");return it->second;}
    bool worker_producer(Task& t,const Group& g){for(Task* a=&t;a;a=task(a->parent))if(a->group==g.id&&g.active.contains(a->id))return true;return false;}
    void require_group_owner(Task& t,const Group& g){auto* member=task(g.owner_task);need(member&&member->tree==t.tree,"E_GROUP","foreign execution tree group");}
    void maybe_join(Group& g){
        if(!g.sealed||g.rows.size()!=g.tasks.size())return;
        Value::List rows;rows.reserve(g.tasks.size());for(auto id:g.tasks)rows.push_back(g.rows.at(id));Value report=Value::list(std::move(rows));
        for(auto id:g.waiters){auto* t=task(id);if(t&&!t->closing&&t->waiting&&t->join==g.id)resume(*t,report);}g.waiters.clear();
    }
    void terminal_in_group(uint64_t gid,uint64_t cid,Value row){
        auto it=groups.find(gid);if(it==groups.end())return;auto& g=it->second;
        g.active.erase(cid);g.pending_ids.erase(cid);g.rows.emplace(cid,std::move(row));
        while(!g.closing&&!g.pending.empty()&&g.active.size()<g.limit){
            auto id=g.pending.front();g.pending.pop_front();g.pending_ids.erase(id);auto* t=task(id);
            if(t&&!t->closing){g.active.insert(id);t->admitted=true;enqueue(*t);peak_active=std::max(peak_active,g.active.size());}
        }maybe_join(g);
    }
    void finish(uint64_t id){
        auto* t=task(id);if(!t)return;t->closing=true;
        // Ending an owner closes its children/subscription scopes first. Child
        // rows are delivered to a live group before that root can disappear.
        auto owned=t->aliases;for(auto cid:owned)close_groups(cid,true);
        std::vector<uint64_t> children(t->children.begin(),t->children.end());for(auto cid:children)if(task(cid))cancel_tree(cid,"cancelled");
        auto row=outcome_value(*t->vm,time,t->commits,t->canceled_reason);uint64_t parent=t->parent,gid=t->group;
        if(trace)trace->event("task_terminal",[&](Json::Object& event){const auto& record=row.as_record();
            event.emplace("task_context",int64_t(t->id));event.emplace("root_context",int64_t(t->id));event.emplace("tree_context",int64_t(t->tree));event.emplace("program_revision",int64_t(t->vm->root_revision()));
            event.emplace("step",int64_t(t->vm->steps()));event.emplace("status",record.at("status").as_text());
            if(t->vm->trap())event.emplace("code",t->vm->trap()->code);});
        if(parent){if(auto* p=task(parent))p->children.erase(id);}
        else{outcomes[id]=row;if(t->vm->state()==VMState::Returned)results[id]=t->vm->result();tree_steps.erase(id);
            auto report=t->vm->constraint_receipts();
            if(report.at("completed").as_int()>0)constraint_reports.emplace(id,std::move(report));}
        for(auto cid:t->aliases){aliases.erase(cid);expired.erase(cid);inboxes.erase(cid);if(bridge)bridge->revoke_context(cid);}
        // erase VM before admitting more: its old version and GC roots leave scope.
        tasks.erase(id);if(gid)terminal_in_group(gid,id,std::move(row));
    }
    bool cancel_tree(uint64_t id,std::string reason,bool nested_timeout=false){
        if(!task(id))return false;
        std::vector<uint64_t> stack{id},order;
        while(!stack.empty()){
            uint64_t next=stack.back();stack.pop_back();auto* t=task(next);if(!t)continue;t->closing=true;t->canceled_reason=next==id&&!nested_timeout?reason:"cancelled";t->token->cancel(reason);
            order.push_back(next);for(auto child:t->children)stack.push_back(child);
            for(auto& [_,g]:groups)if(g.owner_task==next){g.sealed=true;g.closing=true;}
        }
        for(auto it=order.rbegin();it!=order.rend();++it)if(auto* t=task(*it)){t->vm->cancel(reason);finish(*it);}
        return true;
    }
    CallbackTicket authorize(uint64_t context,std::string_view capability,int64_t ttl,int64_t delay,
                             std::chrono::milliseconds wall_ttl){
        auto* t=owner(context);
        need(t!=nullptr,"E_EXPIRED","callback target context is not active");
        require_active(*t);
        need(!t->tx,"E_ATOMIC","callback authorization inside transaction");
        auto revision=t->vm->context_revision(context);
        need(revision.has_value(),"E_EXPIRED","callback target frame has closed");
        need(bool(bridge),"E_FFI_DENIED","callback bridge not enabled");
        return bridge->issue(context,*revision,capability,time,ttl,delay,wall_ttl);
    }
    void revoke_inactive(){
        if(!bridge)return;
        for(auto& [_,t]:tasks)if(!effective_active(*t))
            for(auto cid:t->vm->active_contexts())bridge->revoke_context(cid);
    }
    void drain_callbacks(){
        if(!bridge||!bridge->pending())return;
        for(auto& item:bridge->take_pending()){
            auto& ticket=item.ticket;auto* t=owner(ticket.context);
            auto version=t?t->vm->context_revision(ticket.context):std::nullopt;
            if(!t||!version||*version!=ticket.revision||!effective_active(*t)){
                bridge->revoke(ticket.token);continue;
            }
            if(time>item.deadline){bridge->advance(time);continue;}
            // Queue only the immutable token, not the payload. Revocation
            // releases payload immediately even if a timer remains queued.
            scheduled.push({std::max(time,item.due),5,allocate_event(),EventKind::Callback,
                            ticket.context,ticket.event,{},0,false,ticket.token,ticket.revision});
        }
    }
    Value builtin_request(const Import& imp,const Arguments& args,Heap&,uint64_t context,uint64_t version){
        check_builtin_callback_import(imp);
        need(bridge&&bridge->granted(builtin_callback_id),"E_FFI_DENIED","callback capability not authorized");
        auto it=args.find("input");
        need(args.size()==1&&it!=args.end()&&it->second.kind()==ValueKind::I64,
             "E_TYPE","callback request input must be i64");
        auto ticket=authorize(context,builtin_callback_id,10,4,std::chrono::seconds(30));
        need(ticket.revision==version,"E_VERSION","callback request revision mismatch");
        // Provider executes real C and invokes the SDK sink on a C11 thread;
        // it joins before returning so virtual time does not race wall time.
        int status=bind_builtin_event_request_i64(EventBridge::c_sink,bridge.get(),ticket.token,
                                                   context,version,it->second.as_i64(),1);
        if(status!=BEC_ACCEPTED){bridge->revoke(ticket.token);
            if(status==-1)fail("E_OVERFLOW","C callback arithmetic overflow");
            fail("E_CALLBACK","C callback provider rejected request");}
        return Value::boolean(true);
    }
    void handle(Task& t,const Pause& p){
        switch(p.kind){
        case PauseKind::Emit:{require_active(t);need(!EventBridge::reserved(p.text),"E_CAPABILITY","reserved callback event requires host authority");need(p.args.size()==2,"E_RUNTIME","emit arguments");auto target=positive_id(p.args[1],"event target");
            event_log.push_back(Value::record({{"context",id_value(p.context)},{"target",id_value(target)},{"event",Value::text(p.text)},{"value",p.args[0]},{"time",Value::i64(time)}}));
            const auto id=push(EventKind::Message,target,p.text,p.args[0],0,5);
            trace_pause("event_emitted",t,p,[&](Json::Object& row){row.emplace("event_id",int64_t(id));row.emplace("target_context",int64_t(target));row.emplace("event",p.text);row.emplace("value",trace_value(p.args[0]));});
            resume(t);break;}
        case PauseKind::Wait:{need(p.args.size()<=1,"E_RUNTIME","wait arguments");auto& box=inboxes[p.context];
            auto found=std::find_if(box.begin(),box.end(),[&](const auto& m){return m.name==p.text;});
            if(found!=box.end()){auto value=found->value;const auto id=found->event_id;auto event_name=std::move(found->name);box.erase(found);
                trace_pause("buffered_event_observed",t,p,[&](Json::Object& row){row.emplace("event_id",int64_t(id));row.emplace("event",event_name);row.emplace("value",trace_value(value));});
                resume_wait_event(t,wait_value(true,std::move(value)),id,p.context,event_name,true,true);break;}
            t.waiting=true;t.wait_context=p.context;t.event_name=p.text;++t.generation;
            if(!p.args.empty()){
                const auto id=push(EventKind::Timeout,p.context,p.text,{},nonnegative(p.args[0],"timeout"),10,t.generation);
                trace_pause("wait_timeout_scheduled",t,p,[&](Json::Object& row){
                    row.emplace("event_id",int64_t(id));row.emplace("event",p.text);row.emplace("target_context",int64_t(p.context));
                    row.emplace("generation",int64_t(t.generation));
                });
            }
            break;}
        case PauseKind::GroupNew:{require_active(t);need(p.args.size()==2,"E_RUNTIME","group arguments");
            auto limit=positive_id(p.args[0],"group limit");auto capacity=nonnegative(p.args[1],"pending capacity");need(limit<=1'000'000&&capacity<=1'000'000,"E_RESOURCE","group capacity limit");
            need(next_group<=uint64_t(INT64_MAX),"E_RESOURCE","group ID exhausted");uint64_t gid=next_group++;Group g;g.id=gid;g.owner_context=p.context;g.owner_task=t.id;g.limit=size_t(limit);g.capacity=size_t(capacity);groups.emplace(gid,std::move(g));resume(t,id_value(gid));break;}
        case PauseKind::Spawn:{require_active(t);auto& g=group(positive_id(p.args.at(0),"group"));require_group_owner(t,g);
            need(!g.closing&&(!g.sealed||worker_producer(t,g)),"E_GROUP_CLOSED","group no longer accepts external tasks");
            need(g.active.size()<g.limit||g.pending_ids.size()<g.capacity,"E_BACKPRESSURE","group pending capacity exhausted");
            need(!expired.contains(g.owner_context),"E_GROUP","group owner inactive");bool active=g.active.size()<g.limit;
            auto cid=spawn(p.program,p.version,p.text,p.bindings,g.owner_task,g.id,active);
            g.tasks.push_back(cid);g.members.insert(cid);++spawns;if(active){g.active.insert(cid);peak_active=std::max(peak_active,g.active.size());}
            else{g.pending.push_back(cid);g.pending_ids.insert(cid);peak_pending=std::max(peak_pending,g.pending_ids.size());}
            resume(t,id_value(cid));break;}
        case PauseKind::GroupClose:{require_active(t);auto& g=group(positive_id(p.args.at(0),"group"));require_group_owner(t,g);g.sealed=true;maybe_join(g);resume(t,Value::boolean(true));break;}
        case PauseKind::GroupCancel:{require_active(t);auto& g=group(positive_id(p.args.at(0),"group"));require_group_owner(t,g);auto cid=positive_id(p.args.at(1),"task");need(g.members.contains(cid),"E_GROUP","foreign group task");uint64_t caller=t.id;bool cancelled=cancel_tree(cid,"cancelled");if(auto* live=task(caller))resume(*live,Value::boolean(cancelled));break;}
        case PauseKind::Join:{auto& g=group(positive_id(p.args.at(0),"group"));require_group_owner(t,g);t.waiting=true;t.join=g.id;g.waiters.insert(t.id);maybe_join(g);break;}
        case PauseKind::Now:resume(t,Value::i64(time));break;
        case PauseKind::CellRead:{auto key=text_value(p.args.at(0));auto value=t.tx?t.tx->read(key):cells.read(key);
            trace_pause("state_read",t,p,[&](Json::Object& row){row.emplace("cell",key);row.emplace("transactional",bool(t.tx));row.emplace("value",trace_value(value));});
            resume(t,std::move(value));break;}
        case PauseKind::CellWrite:{require_active(t);need(bool(t.tx),"E_ATOMIC","shared write requires transaction");auto key=text_value(p.args.at(0));t.tx->write(key,p.args.at(1));
            trace_pause("state_write_staged",t,p,[&](Json::Object& row){row.emplace("cell",key);row.emplace("attempt",int64_t(t.attempts));row.emplace("value",trace_value(p.args.at(1)));});
            resume(t,Value::boolean(true));break;}
        case PauseKind::AtomicBegin:{require_active(t);need(!t.tx,"E_ATOMIC","nested atomic region");t.checkpoint=t.vm->snapshot();t.attempts=1;t.tx=std::make_unique<CellTransaction>(cells.begin(t.token));
            trace_pause("atomic_begin",t,p,[&](Json::Object& row){row.emplace("atomic_begin_step",int64_t(p.atomic_begin_step));row.emplace("attempt",1);});resume(t);break;}
        case PauseKind::AtomicEnd:{require_active(t);need(bool(t.tx)&&bool(t.checkpoint),"E_ATOMIC","unmatched atomic end");
            auto stage=t.vm->commit_guard_stage();
            if(stage==CommitGuardStage::Observe){
                need(p.atomic_region<p.program->atomic_regions.size(),"E_ATOMIC","invalid checked atomic region");
                const auto& region=p.program->atomic_regions.at(p.atomic_region);
                std::set<std::string,std::less<>> keys;
                for(const auto& c:p.program->constraints)if(c.boundary==ConstraintBoundary::Commit&&c.atomic_region==p.atomic_region)
                    for(const auto& binding:c.bindings)keys.insert(binding.cell);
                auto observations=t.tx->seal_observations(region,keys);
                // No locks held while the very same VM executes normal
                // predicate activations. This attempt's writes stay sealed.
                t.vm->begin_commit_guard(std::move(observations),t.attempts);enqueue(t);break;
            }
            if(stage==CommitGuardStage::Passed||stage==CommitGuardStage::Rejected){
                bool valid=false;
                if(stage==CommitGuardStage::Passed){
                    // Prepare all receipt content and vector storage BEFORE
                    // attempting publication. The candidate row is not
                    // visible unless this exact sealed tx really commits.
                    auto planned=t.tx->prepare_publication(t.attempts);
                    auto row=planned.json().as_object();row.emplace("context",Json(int64_t(p.context)));row.emplace("version",Json(int64_t(p.version)));
                    row.emplace("constraint_publication",t.vm->commit_guard_evidence());
                    auto prepared_row=from_json(Json(std::move(row)));
                    auto reserve_row=[](auto& rows){if(rows.size()==rows.capacity()){
                        need(rows.size()<rows.max_size(),"E_RESOURCE","commit receipt capacity exhausted");
                        size_t grow=std::min(rows.max_size()-rows.size(),std::max<size_t>(1,rows.size()));rows.reserve(rows.size()+grow);}};
                    reserve_row(t.commits);reserve_row(commits);
                    auto receipt=t.tx->commit_prepared(std::move(planned));valid=receipt.has_value();
                    if(valid){t.commits.push_back(prepared_row);commits.push_back(std::move(prepared_row));
                        trace_pause("atomic_commit",t,p,[&](Json::Object& row){row.emplace("attempt",int64_t(t.attempts));row.emplace("atomic_begin_step",int64_t(p.atomic_begin_step));row.emplace("receipt",trace_commit(*receipt));});}
                }else{
                    // A false verdict might be stale. Validate base versions
                    // with the real lock/cancellation barrier, but NEVER
                    // install writes or increment a committed counter.
                    valid=t.tx->validate_and_abort();
                }
                t.tx.reset();
                if(valid){
                    t.checkpoint.reset();
                    if(stage==CommitGuardStage::Passed){t.vm->accept_guarded_commit();enqueue(t);}
                    else{trace_pause("atomic_reject",t,p,[&](Json::Object& row){row.emplace("attempt",int64_t(t.attempts));row.emplace("atomic_begin_step",int64_t(p.atomic_begin_step));});t.vm->reject_guarded_commit();finish(t.id);}
                }else{
                    trace_pause("atomic_conflict",t,p,[&](Json::Object& row){row.emplace("attempt",int64_t(t.attempts));row.emplace("atomic_begin_step",int64_t(p.atomic_begin_step));row.emplace("reason","version_or_lock_conflict");});
                    t.vm->retry_guarded_commit(*t.checkpoint);
                    need(t.attempts<4096,"E_CONFLICT","transaction retry limit exhausted");++t.attempts;
                    t.tx=std::make_unique<CellTransaction>(cells.begin(t.token));resume(t);
                }
                break;
            }
            need(stage==CommitGuardStage::None,"E_ATOMIC","guarded AtomicEnd has no final attempt verdict");
            auto receipt=t.tx->try_commit(t.attempts);t.tx.reset();
            if(receipt){auto row=commit_value(p,*receipt);t.commits.push_back(row);commits.push_back(row);
                trace_pause("atomic_commit",t,p,[&](Json::Object& e){e.emplace("attempt",int64_t(t.attempts));e.emplace("atomic_begin_step",int64_t(p.atomic_begin_step));e.emplace("receipt",trace_commit(*receipt));});
                t.checkpoint.reset();resume(t);}
            else{trace_pause("atomic_conflict",t,p,[&](Json::Object& row){row.emplace("attempt",int64_t(t.attempts));row.emplace("atomic_begin_step",int64_t(p.atomic_begin_step));row.emplace("reason","version_or_lock_conflict");});
                need(t.attempts<4096,"E_CONFLICT","transaction retry limit exhausted");++t.attempts;t.vm->restore(*t.checkpoint);t.tx=std::make_unique<CellTransaction>(cells.begin(t.token));resume(t);}break;}
        case PauseKind::ForeignCall:{
            require_active(t);need(!t.tx,"E_ATOMIC","foreign call in transaction");
            auto id=t.id;
            auto import=p.program->by_import.find(p.text);
            if(import!=p.program->by_import.end()&&is_builtin_callback_import(p.program->imports.at(import->second))){
                t.vm->execute_foreign_with([this](const Import& imp,const Arguments& args,Heap& heap,
                                                   uint64_t context,uint64_t revision){
                    return builtin_request(imp,args,heap,context,revision);
                });
                if(t.vm->trap())callback_failure=Json::Object{{"context",int64_t(p.context)},
                    {"revision",int64_t(p.version)},{"import",p.text},{"code",t.vm->trap()->code},
                    {"path",t.vm->trap()->path},{"steps",int64_t(t.vm->trap()->steps)}};
            }else t.vm->execute_foreign();
            if(t.vm->state()==VMState::Ready)enqueue(t);else finish(id);
            break;
        }
        }
    }
    void deliver(const Event& e){
        auto before=time;time=std::max(time,e.due);
        if(trace){trace->time(time);trace->event("scheduled_event_dequeued",[&](Json::Object& row){
            row.emplace("event_id",int64_t(e.seq));row.emplace("event_kind",event_kind_name(e.kind));
            row.emplace("event",e.name);row.emplace("target_context",int64_t(e.context));row.emplace("due",e.due);
            row.emplace("generation",int64_t(e.generation));row.emplace("value",trace_value(e.value));
        });}
        if(bridge&&time!=before)bridge->advance(time);
        auto* t=owner(e.context);
        auto disposition=[&](std::string_view status)noexcept{if(trace)trace->event("scheduled_event_disposition",[&](Json::Object& row){
            row.emplace("event_id",int64_t(e.seq));row.emplace("event_kind",event_kind_name(e.kind));
            row.emplace("target_context",int64_t(e.context));row.emplace("event",e.name);row.emplace("due",e.due);
            row.emplace("generation",int64_t(e.generation));row.emplace("status",std::string(status));});};
        if(e.kind==EventKind::Callback){
            if(!bridge)return;
            auto revision=t?t->vm->context_revision(e.context):std::nullopt;
            auto value=bridge->deliver(e.callback,e.context,revision.value_or(0),e.name,time,
                                        t&&revision&&effective_active(*t));
            if(!value)return;
            if(t->waiting&&t->wait_context==e.context&&t->event_name==e.name)resume(*t,wait_value(true,*value));
            else inboxes[e.context].push_back({e.name,std::move(*value),e.seq});
            return;
        }
        if(e.kind==EventKind::Cancel||e.kind==EventKind::Expire){if(t){auto applied=cancel_tree(t->id,e.kind==EventKind::Expire?"timed_out":"cancelled",e.kind==EventKind::Expire&&e.context!=t->id);disposition(applied?"cancelled":"no_active_target");}else disposition("no_active_target");return;}
        if(e.kind==EventKind::Timeout){if(t&&t->waiting&&t->wait_context==e.context&&t->event_name==e.name&&t->generation==e.generation){resume_wait_event(*t,wait_value(false),e.seq,e.context,e.name,false,false);disposition("timeout_response");}else disposition("stale_timeout");return;}
        if(!t||(!effective_active(*t)&&!e.allow_expired)){late_log.push_back(Value::record({{"context",id_value(e.context)},{"event",Value::text(e.name)},{"value",e.value},{"time",Value::i64(time)}}));disposition("late_event");return;}
        if(t->waiting&&t->wait_context==e.context&&t->event_name==e.name){resume_wait_event(*t,wait_value(true,e.value),e.seq,e.context,e.name,false,true);disposition("message_response");}
        else{inboxes[e.context].push_back({e.name,e.value,e.seq});disposition("buffered");}
    }
    void turn(uint64_t id){
        auto* t=task(id);if(!t)return;t->queued=false;if(t->closing||t->waiting||!t->admitted)return;
        try{
            if(trace)trace->time(time);
            t->token->check();
            auto tree=t->tree;auto& consumed=tree_steps.at(tree);
            if(consumed>=limits.max_steps){
                auto* root=task(tree);need(root!=nullptr,"E_RUNTIME","missing execution root");
                root->tx.reset();root->checkpoint.reset();
                root->vm->fail("E_BUDGET","root execution tree dispatch budget exhausted");
                finish(tree);return;
            }
            uint64_t before=t->vm->steps(),regions=t->vm->native_regions();
            auto state=t->vm->run_slice(std::min(quantum,limits.max_steps-consumed));
            auto used=t->vm->steps()-before;consumed+=used;total_steps+=used;
            native_regions+=t->vm->native_regions()-regions;
            max_native_region_ticks=std::max(max_native_region_ticks,t->vm->max_native_region_ticks());
            refresh(*t);
            if(state==VMState::Ready)enqueue(*t);
            else if(state==VMState::Paused){auto p=t->vm->pause();handle(*t,p);}
            else finish(id);
        }catch(const Error& e){if(auto* live=task(id)){live->tx.reset();live->checkpoint.reset();if(e.code=="E_CANCELLED"||e.code=="E_TIMEOUT")cancel_tree(id,e.code=="E_TIMEOUT"?"timed_out":"cancelled");else{live->vm->fail(e.code,e.what());finish(id);}}}
        catch(const std::exception& e){if(auto* live=task(id)){live->tx.reset();live->checkpoint.reset();live->vm->fail("E_RUNTIME",e.what());finish(id);}}
    }
};
Scheduler::Scheduler(std::shared_ptr<const Program> p,Limits l,std::shared_ptr<Heap> h,uint64_t revision,
                     NativeResolver native,uint64_t quantum,std::shared_ptr<HostRegistry> hosts)
    :p_(std::make_unique<Impl>(std::move(p),l,std::move(h),revision,std::move(native),quantum,std::move(hosts))){}
Scheduler::~Scheduler(){if(p_&&p_->bridge)p_->bridge->close();}
void Scheduler::set_head(std::shared_ptr<const Program> p,uint64_t r){
    need(bool(p)&&r>0&&r<=uint64_t(INT64_MAX),"E_VERSION","invalid head");
    if(p_->managed_gc)need(p.get()==p_->program.get()||managed_gc_eligible(*p),"E_TARGET_UNSUPPORTED","managed GC excludes foreign-effect head Program");
    if(p_->native){auto code=p_->native(p);
        need(code&&code->program.get()==p.get(),"E_UNSUPPORTED","new head has no exact compiled code table");}
    p_->program=std::move(p);p_->revision=r;
}
uint64_t Scheduler::submit(std::string_view target,const Arguments& args){return submit_pinned(p_->program,p_->revision,target,args);}
uint64_t Scheduler::submit_closure(Ref ref,const Arguments& args){
    auto cl=p_->heap->closure(ref);
    return p_->spawn(cl.program,cl.revision,{},args,0,0,true,ref);
}
uint64_t Scheduler::submit_pinned(std::shared_ptr<const Program> p,uint64_t r,std::string_view target,const Arguments& args){return p_->spawn(std::move(p),r,target,args);}
std::shared_ptr<EventBridge> Scheduler::callback_bridge(){
    need(!p_->trace&&!p_->managed_gc,"E_TARGET_UNSUPPORTED","virtual trace/managed GC profile does not admit host callback grants");
    if(!p_->bridge)p_->bridge=std::make_shared<EventBridge>();
    return p_->bridge;
}
CallbackTicket Scheduler::authorize_callback(uint64_t context,std::string_view capability,int64_t ttl,
                                               int64_t delay,std::chrono::milliseconds wall_ttl){
    return p_->authorize(context,capability,ttl,delay,wall_ttl);
}
Json Scheduler::callback_stats()const{
    Json result=p_->bridge?p_->bridge->stats():Json(Json::Object{
        {"issued",0},{"accepted",0},{"delivered",0},{"duplicate",0},{"wrong_identity",0},{"wrong_type",0},
        {"expired",0},{"revoked",0},{"unknown",0},{"dropped",0},{"revocations",0},{"live",0},{"pending",0}});
    if(p_->callback_failure)result.as_object().emplace("last_failure",*p_->callback_failure);
    return result;
}
Json Scheduler::debug_position(uint64_t context)const{
    auto* t=p_->owner(context);if(!t)return Json::Object{{"active",false}};
    return t->vm->debug_position();
}
void Scheduler::set_quantum(uint64_t q){
    need(p_->tasks.empty(),"E_RUNTIME","cannot change quantum while contexts are active");
    need(q>0&&q<=65536,"E_BUDGET","invalid scheduling quantum");p_->quantum=q;
}
void Scheduler::set_trace(std::shared_ptr<RuntimeTrace> trace){
    need(p_->tasks.empty()&&p_->next_context==1,"E_RUNTIME","trace must be attached before scheduler roots");
    need(!trace||(!p_->native&&!p_->hosts),"E_TARGET_UNSUPPORTED","trace profile permits interpreted virtual scheduler without external host grants");
    if(trace)trace->bind_execution(false);
    p_->trace=std::move(trace);p_->native_trace_plan.reset();if(p_->trace)p_->trace->time(p_->time);
}
void Scheduler::set_verified_native_trace(std::shared_ptr<RuntimeTrace> trace,std::shared_ptr<const NativeV5Admission> token){
    need(p_->tasks.empty()&&p_->next_context==1,"E_RUNTIME","trace must be attached before scheduler roots");
    need(trace&&p_->native&&!p_->hosts&&!p_->bridge&&token&&token->program().get()==p_->program.get()&&
         token->program()->imports.empty()&&trace->belongs_to(p_->program.get(),p_->revision),
         "E_TARGET_UNSUPPORTED","native trace requires exact verified local virtual Scheduler without live capabilities");
    trace->bind_execution(true);
    p_->trace=std::move(trace);p_->native_trace_plan=std::move(token);p_->trace->time(p_->time);
}
void Scheduler::post(uint64_t context,std::string event,Value value,int64_t delay,int priority,bool allow_expired){need(context>0&&!event.empty(),"E_EVENT","invalid event envelope");need(!EventBridge::reserved(event),"E_CAPABILITY","reserved callback event requires host authority");validate_boundary_value(value,*p_->heap);
    p_->push(Impl::EventKind::Message,context,std::move(event),std::move(value),delay,priority,0,allow_expired,true);}
void Scheduler::cancel_at(uint64_t context,int64_t delay,int priority){const auto id=p_->push(Impl::EventKind::Cancel,context,{},Value{},delay,priority);
    if(p_->trace)p_->trace->event("simulated_cancel_scheduled",[&](Json::Object& row){row.emplace("event_id",int64_t(id));row.emplace("target_context",int64_t(context));row.emplace("delay",delay);row.emplace("priority",priority);});}
bool Scheduler::expire(uint64_t context,std::optional<int64_t> ttl){if(!p_->owner(context))return false;if(ttl)(void)due_time(p_->time,*ttl);p_->expired.insert(context);p_->revoke_inactive();if(ttl){const auto id=p_->push(Impl::EventKind::Expire,context,{},Value{},*ttl,10);
    if(p_->trace)p_->trace->event("expiry_scheduled",[&](Json::Object& row){row.emplace("event_id",int64_t(id));row.emplace("target_context",int64_t(context));row.emplace("delay",*ttl);});}return true;}
bool Scheduler::cancel(uint64_t context,std::string reason){auto* t=p_->owner(context);return t&&p_->cancel_tree(t->id,reason,reason=="timed_out"&&context!=t->id);}
Json Scheduler::run(std::optional<int64_t> until,uint64_t max_turns){
    need(!until||*until>=p_->time,"E_EVENT","cannot rewind virtual clock");uint64_t turns=0;
    while(turns<max_turns){
        p_->drain_callbacks();
        if(p_->ready.empty()&&p_->scheduled.empty())break;
        ++turns;if(!p_->ready.empty()){auto cid=p_->ready.front();p_->ready.pop_front();p_->turn(cid);continue;}
        if(until&&p_->scheduled.top().due>*until){p_->time=*until;break;}auto e=p_->scheduled.top();p_->scheduled.pop();p_->deliver(e);
    }
    if(until&&p_->time<*until&&p_->ready.empty())p_->time=*until;
    if(p_->bridge)p_->bridge->advance(p_->time);
    return Json::Object{{"steps",int64_t(p_->total_steps)},{"time",p_->time},{"active",int64_t(p_->tasks.size())},{"ready",int64_t(p_->ready.size())},{"scheduled",int64_t(p_->scheduled.size())},{"quiescent",p_->ready.empty()&&p_->scheduled.empty()},{"turns",int64_t(turns)},{"peak_group_active",int64_t(p_->peak_active)},{"peak_group_pending",int64_t(p_->peak_pending)},{"spawns",int64_t(p_->spawns)},{"peak_contexts",int64_t(p_->peak_contexts)},
        {"native_regions",int64_t(p_->native_regions)},{"max_native_region_ticks",int64_t(p_->max_native_region_ticks)},
        {"quantum",int64_t(p_->quantum)}};
}
Json Scheduler::result(uint64_t context)const{
    auto it=p_->outcomes.find(context);if(it!=p_->outcomes.end())return inspect_value(it->second);
    for(auto& [gid,g]:p_->groups){auto row=g.rows.find(context);if(row!=g.rows.end())return inspect_value(row->second);}
    auto* t=p_->owner(context);if(!t)return Json::Object{{"context",int64_t(context)},{"status","unknown"}};
    return Json::Object{{"context",int64_t(context)},{"version",int64_t(t->vm->root_revision())},
      {"status",!t->admitted?"pending":t->waiting?"waiting":"ready"},{"reason",nullptr},{"value",nullptr},{"error",nullptr},{"time",p_->time}};
}
Json Scheduler::constraint_receipts(uint64_t context)const{
    auto it=p_->constraint_reports.find(context);if(it!=p_->constraint_reports.end())return it->second;
    auto* owner=p_->owner(context);if(owner&&owner->id==context&&!owner->parent)return owner->vm->constraint_receipts();
    return Json::Object{{"completed",0},{"omitted",0},{"rows",Json::Array{}},{"active",false}};
}
Value Scheduler::value(uint64_t context)const{
    auto it=p_->results.find(context);if(it!=p_->results.end())return it->second;
    auto row=result(context);if(row.contains("error")&&row.at("error").is_object())fail(row.at("error").at("code").as_text(),row.at("error").at("message").as_text());
    fail("E_WAITING","activation incomplete; no successful result");
}
Value Scheduler::call(std::string_view target,const Arguments& args){
    auto id=submit(target,args);
    while(!p_->outcomes.contains(id)){
        p_->drain_callbacks();
        need(!p_->ready.empty()||!p_->scheduled.empty(),"E_WAITING","no ready event can complete context");run({},1);
    }return value(id);
}
Value Scheduler::call_closure(Ref ref,const Arguments& args){
    auto id=submit_closure(ref,args);
    while(!p_->outcomes.contains(id)){
        p_->drain_callbacks();
        need(!p_->ready.empty()||!p_->scheduled.empty(),"E_WAITING","no ready event can complete context");run({},1);
    }return value(id);
}
void Scheduler::release_result(uint64_t context){p_->results.erase(context);p_->outcomes.erase(context);p_->constraint_reports.erase(context);}
namespace {Json export_list(const std::vector<Value>& values){Json::Array out;out.reserve(values.size());for(auto& v:values)out.push_back(inspect_value(v));return out;}}
Json Scheduler::events()const{return export_list(p_->event_log);}
Json Scheduler::late_events()const{return export_list(p_->late_log);}
Json Scheduler::commit_receipts()const{return export_list(p_->commits);}
int64_t Scheduler::now() const noexcept{return p_->time;}
CellStore& Scheduler::cells() noexcept{return p_->cells;}
Heap& Scheduler::heap() noexcept{p_->heap_exposed=true;return *p_->heap;}
Sweep Scheduler::collect(){return p_->heap->collect(p_->all_roots(std::numeric_limits<size_t>::max()).take());}
void Scheduler::enable_owned_managed_gc(size_t max_objects){
    need(p_->owns_heap&&!p_->heap_exposed&&!p_->managed_gc&&!p_->hosts&&!p_->bridge&&
         p_->tasks.empty()&&p_->next_context==1&&p_->scheduled.empty()&&managed_gc_eligible(*p_->program)&&p_->heap->pressure().allocated==0,
         "E_TARGET_UNSUPPORTED","managed GC needs exclusive owned empty Scheduler heap before roots, no foreign capabilities");
    need(max_objects>0&&max_objects<=managed_heap_default_objects,"E_INPUT","invalid managed heap object limit");
    if(p_->heap->pressure().limit!=max_objects)p_->heap=std::make_shared<Heap>(max_objects);
    p_->managed_gc=std::make_unique<ManagedGc>(*p_->heap);
}
Json Scheduler::managed_gc_report()const{return p_->managed_gc?p_->managed_gc->report(p_->heap_exposed):Json(nullptr);}

Json run_thread_vm(std::shared_ptr<const Program> program,std::string_view target,const Arguments& args,
    CellStore& cells,std::shared_ptr<CancelToken> token,Limits limits,uint64_t revision,
    std::shared_ptr<Heap> heap,std::function<uint64_t()> ids,NativeResolver native,std::shared_ptr<HostRegistry> hosts){
    need(program&&std::none_of(program->constraints.begin(),program->constraints.end(),[](const ConstraintRelation& c){return c.boundary==ConstraintBoundary::Commit;}),
         "E_TARGET_UNSUPPORTED","guarded atomic commit requires checked scheduler; parallel worker admission not implemented");
    static std::atomic<uint64_t> global_ids{1};if(!ids)ids=[](){return global_ids.fetch_add(1,std::memory_order_relaxed);};
    if(!token)token=std::make_shared<CancelToken>();
    VM vm(std::move(program),limits,heap,revision,std::move(ids),std::move(native),std::move(hosts));
    vm.set_action_guard([token](uint64_t){token->check();});vm.start(target,args);
    std::unique_ptr<CellTransaction> tx;std::optional<VM::Checkpoint> checkpoint;uint64_t attempts=0;std::vector<Value> receipts;
    for(;;){token->check();auto state=vm.run_slice(128);
        if(state==VMState::Ready)continue;
        if(state==VMState::Returned){need(!tx,"E_ATOMIC","unfinished transaction at return");return Json::Object{{"context",int64_t(vm.root_context())},{"version",int64_t(vm.root_revision())},{"status","returned"},{"value",to_json(vm.raw_value())},{"reason",vm.exit_reason()},{"steps",int64_t(vm.steps())},{"commits",export_list(receipts)}};}
        if(state==VMState::Failed||state==VMState::Cancelled){if(vm.trap())throw *vm.trap();fail("E_RUNTIME","worker activation stopped");}
        auto p=vm.pause();
        switch(p.kind){
        case PauseKind::CellRead:{auto key=text_value(p.args.at(0));vm.resume(tx?tx->read(key):cells.read(key));break;}
        case PauseKind::CellWrite:need(bool(tx),"E_ATOMIC","shared write requires transaction");tx->write(text_value(p.args.at(0)),p.args.at(1));vm.resume(Value::boolean(true));break;
        case PauseKind::AtomicBegin:need(!tx,"E_ATOMIC","nested transaction");checkpoint=vm.snapshot();attempts=1;tx=std::make_unique<CellTransaction>(cells.begin(token));vm.resume();break;
        case PauseKind::AtomicEnd:{need(bool(tx)&&bool(checkpoint),"E_ATOMIC","unmatched transaction end");auto receipt=tx->try_commit(attempts);tx.reset();
            if(receipt){receipts.push_back(commit_value(p,*receipt));checkpoint.reset();vm.resume();}
            else{need(attempts<4096,"E_CONFLICT","transaction retry limit exhausted");++attempts;std::this_thread::yield();vm.restore(*checkpoint);tx=std::make_unique<CellTransaction>(cells.begin(token));vm.resume();}break;}
        default:fail("E_UNSUPPORTED","async, virtual-clock or host effect boundary requires event scheduler (not parallel worker)");
        }
    }
}
} // namespace bind::sched
