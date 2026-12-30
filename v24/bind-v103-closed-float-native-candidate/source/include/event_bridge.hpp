#pragma once
#include "bind_event_c.h"
#include "value_ops.hpp"
#include <chrono>
#include <memory>
#include <optional>
#include <string_view>
#include <vector>

namespace bind::sched {
class Scheduler;
inline constexpr std::string_view callback_prefix="@callback/";
inline constexpr std::string_view builtin_callback_id="builtin-c.i64";

struct CallbackTicket {
    BindEventToken token{};
    uint64_t context=0,revision=0;
    std::string event;
};
struct CallbackDelivery {
    CallbackTicket ticket;
    int64_t due=0,deadline=0;
};

// Shared C++ SDK mailbox. Trusted host code explicitly registers concrete
// JSON-payload types. Only Scheduler may mint authority after checking actual
// live context/version and transaction eligibility. Provider threads enqueue;
// they never enter the Scheduler or execute graph code.
class EventBridge {
    struct Impl;
    std::unique_ptr<Impl> p_;
public:
    explicit EventBridge(size_t capacity=4096);
    ~EventBridge();
    EventBridge(const EventBridge&)=delete;
    EventBridge& operator=(const EventBridge&)=delete;
    void grant(std::string capability,const Json& data_type);
    bool granted(std::string_view capability) const;
    static bool reserved(std::string_view event);
    int receive(const BindEventEnvelope&) noexcept;
    static int c_sink(void*,const BindEventEnvelope*) noexcept;
    Json stats() const;
    // Retain a shared_ptr<EventBridge> until every registered C producer has
    // stopped/joined. Scheduler destruction closes the mailbox; retained
    // endpoints then fail closed, instead of dereferencing a Scheduler.
    void close() noexcept;
private:
    friend class Scheduler;
    CallbackTicket issue(uint64_t context,uint64_t revision,std::string_view capability,
                         int64_t now,int64_t ttl,int64_t delay,std::chrono::milliseconds wall_ttl);
    std::vector<CallbackDelivery> take_pending();
    std::optional<Value> deliver(BindEventToken,uint64_t context,uint64_t revision,
                                 std::string_view event,int64_t now,bool active);
    void revoke_context(uint64_t context);
    void revoke(BindEventToken);
    void advance(int64_t now);
    bool pending() const noexcept;
};
void grant_builtin_callback(Scheduler&);
bool is_builtin_callback_import(const Import&);
void check_builtin_callback_import(const Import&);
} // namespace bind::sched
