#pragma once
#include "ir.hpp"
#include <functional>
#include <memory>
#include <optional>
#include <string>

namespace bind::durable {
// A host adapter owns an independently durable effect/receipt ledger. It is
// called only outside the local journal transaction. The adapter is trusted
// by capability configuration; caller-controlled network bytes are not.
class Service {
public:
    virtual ~Service()=default;
    virtual void submit(const Json& intent)=0;
    virtual std::optional<int64_t> next_due()=0;
    virtual Json::Array pending(int64_t now)=0;
    virtual void acknowledge(std::string_view delivery)=0;
    virtual Json stop_lease(std::string_view intent,int64_t now)=0;
    virtual Json watch_lease(std::string_view intent,int64_t now,std::string_view action)=0;
    virtual Json lease_ack(std::string_view intent,int64_t now)=0;
};
using Fault=std::function<void(std::string_view)>;
class DurableRuntime {
    struct Impl;
    std::unique_ptr<Impl> p_;
public:
    explicit DurableRuntime(std::string path,std::shared_ptr<Service>,Fault fault={},uint64_t budget=100000);
    ~DurableRuntime();
    DurableRuntime(const DurableRuntime&)=delete;
    DurableRuntime& operator=(const DurableRuntime&)=delete;
    int64_t now() const;
    std::optional<std::string> head() const;
    std::string publish(const Json& graph);
    std::string publish_snapshot(const Json& envelope);
    Json::Array versions() const;
    Json::Array collect_versions();
    std::string start(std::string root,const Json& state,std::optional<std::string> version={},std::string event="start",Json payload={},int64_t priority=0);
    std::string post(std::string root,std::string kind,Json payload={},std::optional<int64_t> at={},int64_t priority=1,std::optional<std::string> event_id={},Json context=Json("root"));
    uint64_t run_until(int64_t until,uint64_t max_events=100000);
    void resume_at(int64_t when);
    Json::Array events(std::string_view root) const;
    Json::Array outputs(std::string_view root) const;
    Json::Array intents(std::string_view root) const;
    Json::Array contexts(std::string_view root) const;
    Json::Array leases(std::string_view root) const;
    Json::Array operations(std::string_view root) const;
    Json::Array receipts(std::string_view root) const;
    Json root(std::string_view root) const;
    Json report(std::string_view root) const;
};
std::string hash_json(const Json&);
}
