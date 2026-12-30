#pragma once
#include "ir.hpp"
#include "value.hpp"
#include "vm.hpp"
#include "event_bridge.hpp"
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <optional>
#include <set>
#include <shared_mutex>
#include <thread>
#include <unordered_map>

namespace bind::sched {

// Only cancellation and the actual commit linearization point share this
// per-task gate. It is not a global scheduler or program lock.
class CancelToken {
    friend class CellTransaction;
    friend class ThreadGroup;
    mutable std::mutex gate_;
    std::atomic<bool> cancelled_{false};
    std::string reason_;
    std::atomic<uint64_t> commits_{0};
public:
    bool cancel(std::string reason="cancelled");
    bool cancelled() const noexcept { return cancelled_.load(std::memory_order_acquire); }
    std::string reason() const;
    void check() const;
    uint64_t commits() const noexcept { return commits_.load(std::memory_order_relaxed); }
};

struct CommitReceipt {
    bool committed=false;
    uint64_t attempts=1;
    std::map<std::string,uint64_t,std::less<>> reads,writes;
    Json json() const;
};
class CellTransaction;
class CellStore;
class Scheduler;
// Restricted, copyable callback view. It can safely be retained by host code,
// but all operations after its transaction finishes (or on another thread)
// are rejected. No commit/abort primitive is exposed to a nested callback.
class CellView {
    friend class CellStore;
    struct Session;
    std::shared_ptr<Session> session_;
    explicit CellView(std::shared_ptr<Session> s):session_(std::move(s)){}
    CellTransaction& access() const;
public:
    CellView(const CellView&)=default;
    CellView& operator=(const CellView&)=default;
    Value read(std::string_view key) const;
    void write(std::string_view key,Value value) const;
};
struct CallbackCommit : CommitReceipt {
    Value value;
};
using CellCallback=std::function<Value(CellView&)>;
using SteadyDuration=std::chrono::steady_clock::duration;
using SteadyDeadline=std::chrono::steady_clock::time_point;
class CellStore {
    friend class CellTransaction;
    struct Cell {
        std::mutex mutex;
        uint64_t version=0;
        std::shared_ptr<const Value> value;
        explicit Cell(Value v):value(std::make_shared<const Value>(std::move(v))){}
    };
    mutable std::shared_mutex registry_;
    std::map<std::string,std::shared_ptr<Cell>,std::less<>> cells_;
    std::shared_ptr<Cell> lookup(std::string_view key) const;
public:
    void create(std::string key,Value initial);
    Value read(std::string_view key) const;
    std::pair<uint64_t,Value> read_version(std::string_view key) const;
    std::vector<Value> roots() const; // quiescent global GC safe-point only
    std::vector<Value> roots_limited(size_t max_values) const;
    CellTransaction begin(std::shared_ptr<CancelToken> token={});
    // Callback is repeatable/side-effect-free except through CellView. Nested
    // success joins the outer attempt; failure restores tentative writes but
    // keeps observed reads. Only outer successful commit publishes.
    CallbackCommit transaction(CellCallback callback,std::shared_ptr<CancelToken> token={},
                               uint64_t max_retries=4096,std::optional<SteadyDuration> timeout={});
};
class CellTransaction {
    friend class CellStore;
    friend class Scheduler;
    struct Snapshot {std::shared_ptr<CellStore::Cell> cell;uint64_t version;std::shared_ptr<const Value> value;};
    CellStore* store_;
    std::shared_ptr<CancelToken> token_;
    std::thread::id owner_;
    std::map<std::string,Snapshot,std::less<>> snapshots_;
    std::map<std::string,std::shared_ptr<const Value>,std::less<>> writes_;
    std::set<std::string,std::less<>> reads_;
    bool active_=true,sealed_=false;
    std::optional<SteadyDeadline> deadline_;
    CellTransaction(CellStore& s,std::shared_ptr<CancelToken> t,std::optional<SteadyDeadline> deadline={});
    void check() const;
    Snapshot& touch(std::string_view key);
    // Exact same active transaction; freeze staged writes before invoking
    // any language commit predicate. No scheduler/global-store reads here.
    CommitObservations seal_observations(const AtomicRegion&,const std::set<std::string,std::less<>>&);
    CommitReceipt prepare_publication(uint64_t attempt) const;
    std::optional<CommitReceipt> commit_prepared(CommitReceipt);
    bool validate_and_abort(); // validate only: never install writes/count commit
    bool finish_locked(const CommitReceipt* publication);
public:
    CellTransaction(const CellTransaction&)=delete;
    CellTransaction& operator=(const CellTransaction&)=delete;
    CellTransaction(CellTransaction&&) noexcept;
    CellTransaction& operator=(CellTransaction&&) noexcept;
    Value read(std::string_view key);
    void write(std::string_view key,Value value);
    // False/nullopt means retry from a complete VM checkpoint. No partial
    // write, I/O or user callback occurs during publication.
    std::optional<CommitReceipt> try_commit(uint64_t attempt=1);
    void abort() noexcept { active_=false; }
};

// A real native OS-thread group. A registered running producer can add work
// after external sealing. Joining is allowed only after sealing AND every
// registered task is terminal; admission, registration and terminal accounting
// share the same mutex. Actual VM tasks use this group via the adapter.
class ThreadGroup;
struct TaskContext {
    uint64_t id;
    CancelToken& token;
    std::shared_ptr<CancelToken> shared_token;
    ThreadGroup& group;
    using Function=std::function<Json(TaskContext&)>;
    uint64_t spawn(Function task);
};
struct TaskOutcome {
    uint64_t id=0;
    std::string status="pending";
    Json value;
    std::string error;
    std::string message;
    uint64_t commits=0;
    std::thread::id thread;
    Json json() const;
};
class ThreadGroup {
public:
    // An explicit external producer reserved before seal. Group must outlive
    // the lease. The lease holds completion open (even with zero tasks) until
    // closed or destroyed; a timed join never invalidates it.
    class ProducerLease {
        friend class ThreadGroup;
        std::atomic<ThreadGroup*> group_{nullptr};
        uint64_t identity_=0;
        ProducerLease(ThreadGroup& g,uint64_t id):group_(&g),identity_(id){}
    public:
        ProducerLease(const ProducerLease&)=delete;
        ProducerLease& operator=(const ProducerLease&)=delete;
        ProducerLease(ProducerLease&& other) noexcept;
        ProducerLease& operator=(ProducerLease&& other) noexcept;
        ~ProducerLease(){close();}
        uint64_t submit(TaskContext::Function f);
        void close() noexcept;
    };
private:
    friend struct TaskContext;
    struct Task {
        uint64_t id;
        TaskContext::Function fn;
        std::shared_ptr<CancelToken> token=std::make_shared<CancelToken>();
        TaskOutcome outcome;
        explicit Task(uint64_t i,TaskContext::Function f):id(i),fn(std::move(f)){outcome.id=i;}
    };
    mutable std::mutex mutex_;
    std::condition_variable cv_;
    bool sealed_=false,stop_=false;
    const size_t capacity_;
    size_t terminal_=0,active_=0,peak_=0;
    uint64_t next_=1,next_producer_=1;
    std::set<uint64_t> producers_;
    std::set<std::thread::id> running_;
    std::deque<std::shared_ptr<Task>> queue_;
    std::map<uint64_t,std::shared_ptr<Task>> tasks_;
    std::vector<std::thread> workers_;
    uint64_t admit(TaskContext::Function,uint64_t producer,uint64_t lease=0);
    void release_producer(uint64_t) noexcept;
    std::vector<TaskOutcome> join_impl(std::optional<SteadyDeadline>);
    bool done() const noexcept {return sealed_&&producers_.empty()&&terminal_==tasks_.size();}
    void worker();
public:
    explicit ThreadGroup(size_t workers,size_t max_pending=100000);
    ThreadGroup(const ThreadGroup&)=delete;
    ThreadGroup& operator=(const ThreadGroup&)=delete;
    ~ThreadGroup();
    uint64_t submit(TaskContext::Function f){return admit(std::move(f),0);}
    bool cancel(uint64_t id,std::string reason="cancelled");
    void seal();
    ProducerLease reserve_producer();
    std::vector<TaskOutcome> join();
    // Deadline only bounds observation. E_TIMEOUT is nonterminal: work and
    // registered producer leases remain alive, and can be cancelled/joined.
    std::vector<TaskOutcome> join(SteadyDuration timeout);
    size_t peak_active() const;
    size_t task_count() const;
};

// An immutable operation key/request digest ledger for explicit native host
// receipt boundaries. It has *no* external-effect implementation or durable
// disk recovery; missing capabilities must be rejected. Authorization is tied
// to the actual registered intent and payload, not an arbitrary stale context.
class ReceiptLedger {
public:
    struct Intent {std::string key,endpoint;Json payload;uint64_t context=0;bool allow_expired=false;};
    struct Receipt {std::string id,key,endpoint;Json payload;bool terminal=false,success=false;};
    struct Observation {bool accepted=false,duplicate=false;std::string status;};
private:
    std::map<std::string,Intent,std::less<>> intents_;
    std::map<std::string,Receipt,std::less<>> deliveries_;
    struct Operation {std::string status="unknown";std::string receipt;Json payload;std::string endpoint;};
    std::map<std::string,Operation,std::less<>> operations_;
public:
    void register_intent(std::string id,Intent intent,bool active);
    Observation observe(std::string_view intent,const Receipt&,bool active,bool expired);
    std::string status(std::string_view key) const;
    size_t receipt_count() const noexcept {return deliveries_.size();}
};

// Deterministic asynchronous native bytecode scheduler. Pure calls need not
// pass through this class. All paused contexts share one real Heap and immutable
// Program versions; GC is only permitted at its quiescent safe points.
class Scheduler {
    struct Impl;
    std::unique_ptr<Impl> p_;
public:
    explicit Scheduler(std::shared_ptr<const Program>, Limits={}, std::shared_ptr<Heap> = {},
                       uint64_t revision=1,NativeResolver native={},uint64_t quantum=1,
                       std::shared_ptr<HostRegistry> hosts={});
    ~Scheduler();
    Scheduler(const Scheduler&)=delete;
    Scheduler& operator=(const Scheduler&)=delete;
    void set_head(std::shared_ptr<const Program>,uint64_t revision);
    uint64_t submit(std::string_view target={},const Arguments& args={});
    uint64_t submit_closure(Ref,const Arguments& args={});
    uint64_t submit_pinned(std::shared_ptr<const Program>,uint64_t revision,std::string_view target={},const Arguments& args={});
    std::shared_ptr<EventBridge> callback_bridge();
    CallbackTicket authorize_callback(uint64_t context,std::string_view capability,int64_t ttl=10,int64_t delay=0,
                                      std::chrono::milliseconds wall_ttl=std::chrono::seconds(30));
    Json callback_stats() const;
    Json debug_position(uint64_t context) const;
    void set_quantum(uint64_t quantum);
    void set_trace(std::shared_ptr<RuntimeTrace>); // before any admitted roots/tasks
    void set_verified_native_trace(std::shared_ptr<RuntimeTrace>,std::shared_ptr<const NativeV5Admission>);
    void post(uint64_t context,std::string event,Value value,int64_t delay=0,int priority=5,bool allow_expired=false);
    void cancel_at(uint64_t context,int64_t delay,int priority=0);
    bool expire(uint64_t context,std::optional<int64_t> ttl={});
    bool cancel(uint64_t context,std::string reason="cancelled");
    Json run(std::optional<int64_t> until={},uint64_t max_turns=10'000'000);
    Json result(uint64_t context) const;
    // Root VM diagnostics, separate from business outcome/group row values.
    Json constraint_receipts(uint64_t context) const;
    Value value(uint64_t context) const;
    Value call(std::string_view target={},const Arguments& args={});
    Value call_closure(Ref,const Arguments& args={});
    void release_result(uint64_t context);
    Json events() const;
    Json late_events() const;
    Json commit_receipts() const;
    int64_t now() const noexcept;
    CellStore& cells() noexcept;
    Heap& heap() noexcept;
    Sweep collect();
    void enable_owned_managed_gc(size_t max_objects=2000000);
    Json managed_gc_report() const;
};

// True OS-thread entry for a non-suspending worker translated by the same
// frontend. Atomic/cell boundary pauses are mediated by shared Cells and a
// per-worker cancellation gate; any event/group/I/O pause is explicitly
// unsupported in this worker executor, not silently simulated or ignored.
Json run_thread_vm(std::shared_ptr<const Program>,std::string_view target,const Arguments&,
                   CellStore&,std::shared_ptr<CancelToken>,Limits={},uint64_t revision=1,
                   std::shared_ptr<Heap> heap={},std::function<uint64_t()> ids={},
                   NativeResolver native={},std::shared_ptr<HostRegistry> hosts={});

} // namespace bind::sched
