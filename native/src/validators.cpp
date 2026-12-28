#include "validators.hpp"
#include "vm.hpp"

namespace bind {
namespace {
// Independent finite-domain business oracle. The candidate source does not
// supply the expected output, policy cap, or whether validation is required.
// For stock 0..10 and requests -2..10, mandatory small orders 1..4,
// discretionary orders 5..8, never overstock/over-cap/negative, and exact
// conservation of available + held are checked against actual native output.
bool inventory(const ValidationCandidate& candidate,const ValidationControl& control){
    const auto& p=*candidate.program;
    auto found=p.by_id.find("reserve");
    const Json returns=Json::Object{{"record",Json::Object{{"accepted","bool"},{"available","i64"},{"held","i64"}}}};
    if(found==p.by_id.end()||p.entry!=found->second||!p.imports.empty())return false;
    const auto& fn=p.functions.at(found->second);
    if(fn.effect_mask!=0||fn.ports!=std::vector<std::string>{"requested","stock"}||
       fn.param_types!=std::vector<Json>{"i64","i64"}||fn.returns!=returns||!fn.type_params.empty())return false;
    for(int64_t stock=0;stock<=10;++stock)for(int64_t requested=-2;requested<=10;++requested){
        control.checkpoint();
        // Isolated VM: no scheduler, host registry, external capability, or
        // shared mutable state. Separate per-case deterministic work bound.
        VM vm(candidate.program,Limits{10'000,256},nullptr,candidate.revision);
        const auto actual=vm.call("reserve",{{"stock",Value::i64(stock)},{"requested",Value::i64(requested)}});
        if(actual.kind()!=ValueKind::Record)return false;
        const auto& record=actual.as_record();
        if(record.size()!=3||!record.contains("accepted")||!record.contains("available")||!record.contains("held"))return false;
        const auto& accepted=record.at("accepted");
        const auto& available=record.at("available");
        const auto& held=record.at("held");
        if(accepted.kind()!=ValueKind::Bool||available.kind()!=ValueKind::I64||held.kind()!=ValueKind::I64)return false;
        const bool eligible=requested>0&&requested<=stock&&requested<=8;
        if((accepted.as_bool()&&!eligible)||(!accepted.as_bool()&&eligible&&requested<=4))return false;
        const auto expected_held=accepted.as_bool()?requested:0;
        if(held.as_i64()!=expected_held||available.as_i64()!=stock-expected_held)return false;
    }
    return true;
}
}
ValidatorPolicy registered_validator(std::string_view id,std::chrono::milliseconds timeout){
    if(id=="inventory-capacity-v1")return {std::string(id),inventory,timeout};
    throw Error("E_VALIDATOR","unknown registered validator: "+std::string(id));
}
} // namespace bind
