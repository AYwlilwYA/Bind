#pragma once
#include "durability.hpp"
#include <memory>

namespace bind::sample {
// Independent local simulated provider. Fictitious minor-unit ledger; no
// graph execution, no external network API, no actual money.
class PaymentProvider final : public durable::Service {
    struct Impl;std::unique_ptr<Impl> p_;
public:
    explicit PaymentProvider(std::string path,bool dedup=true);
    ~PaymentProvider() override;
    void plan(std::string key,const Json::Array& entries,Json override_receipt=Json::Object{},
              Json::Array stuck={},Json::Array isolated={});
    void submit(const Json&) override;
    std::optional<int64_t> next_due() override;
    Json::Array pending(int64_t now) override;
    void acknowledge(std::string_view) override;
    Json stop_lease(std::string_view,int64_t now) override;
    Json watch_lease(std::string_view,int64_t now,std::string_view action) override;
    Json lease_ack(std::string_view,int64_t now) override;
    void replay_delivery(std::string_view);
    int64_t balance() const;
    Json::Array requests() const;
    Json::Array debits() const;
    Json::Array receipts() const;
    Json::Array leases() const;
    Json report() const;
    Json child_status(std::string_view request); // actual owned-child waitpid
};
}
