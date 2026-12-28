#include "versions.hpp"
#include "vm.hpp"
#include "digest.hpp"
#include <atomic>
#include <chrono>
#include <fstream>
#include <iostream>
#include <latch>
#include <sstream>
#include <thread>
#include <type_traits>
using namespace bind;
using namespace std::chrono_literals;
namespace {
void check(bool yes,const char* message){if(!yes)throw std::runtime_error(message);}
template<class F> void expect(F&& f,std::string_view code){
    try{f();}catch(const Error& error){if(error.code==code)return;throw std::runtime_error("expected "+std::string(code)+", got "+error.code+": "+error.what());}
    throw std::runtime_error("expected error "+std::string(code));
}
Json graph(){return parse(R"({"schema":1,"entry":"add","defs":{"add":{"params":{},"returns":"i64","body":[{"op":"end","value":{"op":"const","value":1}}]}}})");}
const Json::Array path{"defs","add","body",0,"value","value"};
int64_t number(const ValidationCandidate& c){return c.graph->at("defs").at("add").at("body").as_array()[0].at("value").at("value").as_int();}
int64_t execute(const VersionStore& store){auto p=store.pin();return VM(p.program,{},nullptr,p.revision).call().as_i64();}
Json rehash(Json e){e.as_object().erase("transport_hash");e.as_object()["transport_hash"]=sha256_bytes(dump(e));return e;}
void basic(){
    // Frozen Python negative: reject value9, mutation cannot alter candidate.
    static_assert(std::is_const_v<std::remove_reference_t<decltype(*std::declval<ValidationCandidate>().graph)>>);
    static_assert(std::is_const_v<std::remove_reference_t<decltype(*std::declval<ValidationCandidate>().program)>>);
    int calls=0;
    bool reject_old=false;
    ValidatorPolicy policy{"frozen-python-equivalence-v1",[&](const auto& c,const auto& control){
        ++calls;control.checkpoint();
        check(sha256_bytes(dump(*c.graph))==c.content_hash,"invalid candidate hash");
        check(c.program&&VM(c.program).call().as_i64()==number(c),"checked program is not candidate");
        auto detached=*c.graph;detached.at("entry")="other";
        check(c.graph->at("entry")==Json("add"),"detached mutation affected immutable candidate");
        if(number(c)==7)throw std::runtime_error("intentional validator exception");
        return number(c)!=9&&!(reject_old&&number(c)==1);
    }};
    VersionStore s(graph(),policy);
    auto original=s.export_snapshot();check(calls==1&&s.current()==1&&execute(s)==1,"initial validation");
    expect([&]{s.bind(path,9,1);},"E_VALIDATOR_REJECT");
    expect([&]{s.bind(path,7,1);},"E_VALIDATOR_THROW");
    check(calls==3&&s.live()==1&&s.export_snapshot()==original,"rejected/thrown candidate leaked");
    expect([&]{s.bind(path,"not-an-i64",1,true);},"E_TYPE");
    check(calls==3&&s.export_snapshot()==original,"external validator bypassed internal lower");
    check(s.bind(path,2,1)==2&&execute(s)==2,"positive publication");
    auto accepted=s.export_snapshot(),receipt=s.validation_receipt();
    auto core=accepted;core.as_object().erase("validator");core.as_object().erase("transport_hash");
    check(receipt==accepted.at("validator")&&receipt.at("revision")==Json(2)&&receipt.at("parent")==Json(1)&&
      receipt.at("content_hash")==accepted.at("content_hash")&&receipt.at("store_id")==accepted.at("store_id")&&
      receipt.at("snapshot_hash")==Json(sha256_bytes(dump(core))),"receipt not bound to exact immutable snapshot");
    expect([&]{VersionStore::restore_snapshot(accepted);},"E_VALIDATOR");
    const auto protected_id=accepted.at("store_id").as_text();
    check(protected_id=="p:"+sha256_bytes(policy.id)+":"+protected_id.substr(67)&&protected_id.size()==99,
          "protected identity does not commit to policy");
    // Reproduce real old downgrade: remove receipt, recompute unkeyed hash;
    // a still-protected identity may never be read as a legacy unprotected one.
    auto stripped=accepted;stripped.as_object().erase("validator");stripped=rehash(stripped);
    expect([&]{VersionStore::restore_snapshot(stripped);},"E_VALIDATOR");
    expect([&]{VersionStore::restore_snapshot(stripped,policy);},"E_VALIDATOR");
    auto relabelled=stripped;relabelled.at("store_id")=protected_id.substr(67);relabelled=rehash(relabelled);
    auto unrelated=VersionStore::restore_snapshot(relabelled);
    check(unrelated->validation_receipt().is_null()&&unrelated->export_snapshot().at("store_id")!=Json(protected_id),
          "same protected store identity escaped policy");
    expect([&]{VersionStore::restore_snapshot(relabelled,{}, {},protected_id);},"E_VERSION");
    expect([&]{VersionStore::restore_snapshot(relabelled,policy,{},protected_id);},"E_VERSION");
    auto pinned=VersionStore::restore_snapshot(accepted,policy,{},protected_id);
    check(pinned->export_snapshot()==accepted,"same-ID explicit policy/pin failed");

    expect([&]{VersionStore::restore_snapshot(accepted,{"other",policy.callback});},"E_VALIDATOR");
    auto corrupt=accepted;corrupt.at("validator").at("snapshot_hash")="wrong";
    expect([&]{VersionStore::restore_snapshot(rehash(corrupt),policy);},"E_VALIDATOR");
    auto restored=VersionStore::restore_snapshot(accepted,policy);
    check(restored->export_snapshot()==accepted&&execute(*restored)==2,"fresh validated restore differs");
    expect([&]{VersionStore::restore_snapshot(accepted,{policy.id,[](const auto&,const auto&){return false;}});},"E_VALIDATOR_REJECT");
    reject_old=true;
    expect([&]{s.rollback(1,2);},"E_VALIDATOR_REJECT");
    expect([&]{s.bind(path,Json(),2);},"E_VALIDATOR_REJECT");
    check(s.export_snapshot()==accepted,"rejected rollback/unbind changed head");
    reject_old=false;
    check(s.rollback(1,2)==3&&execute(s)==1,"rollback did not revalidate/publish");
    auto original_legacy=VersionStore(graph()).export_snapshot();
    check(original_legacy.as_object().size()==9&&!original_legacy.contains("validator")&&VersionStore::restore_snapshot(original_legacy)->validation_receipt().is_null(),"old envelope compatibility");
    auto protected_legacy=VersionStore::restore_snapshot(original_legacy,policy);
    check(protected_legacy->validation_receipt().at("id")==Json(policy.id)&&
        protected_legacy->export_snapshot().at("store_id")!=original_legacy.at("store_id"),"explicit adoption must create a new protected identity");
    expect([&]{VersionStore bad(graph(),{"reject-initial",[](const auto&,const auto&){return false;}});},"E_VALIDATOR_REJECT");
    std::cout<<"frozen Python-equivalent reject + const candidate isolation, initial/reject/throw/structural lower/rollback/unbind/receipt/restore and same-ID downgrade rejection passed\n";
}
void timeout_cancel(){
    VersionStore slow(graph(),{"deadline",[](const auto& c,const auto& control){
        if(c.revision>1)std::this_thread::sleep_for(45ms); // noncooperative late true ignored
        else control.checkpoint();
        return true;
    },20ms});
    auto before=slow.export_snapshot();auto start=std::chrono::steady_clock::now();
    expect([&]{slow.bind(path,2,1);},"E_VALIDATOR_TIMEOUT");
    check(std::chrono::steady_clock::now()-start>=20ms&&slow.export_snapshot()==before,"late callback published");
    std::latch entered(1);
    VersionStore cancellable(graph(),{"stop",[&](const auto& c,const auto& control){
        if(c.revision>1&&number(c)==5){entered.count_down();while(true){control.checkpoint();std::this_thread::sleep_for(1ms);}}
        control.checkpoint();return true;
    },2s});
    auto ordinary=cancellable.export_snapshot();std::stop_source stopped;stopped.request_stop();
    expect([&]{cancellable.bind(path,3,1,false,stopped.get_token());},"E_VALIDATOR_CANCELLED");
    check(cancellable.export_snapshot()==ordinary,"pre-cancelled candidate published");
    std::stop_source stop;std::string result;
    std::thread worker([&]{try{cancellable.bind(path,5,1,false,stop.get_token());result="PUBLISHED";}catch(const Error& e){result=e.code;}});
    entered.wait();stop.request_stop();worker.join();
    check(result=="E_VALIDATOR_CANCELLED"&&cancellable.export_snapshot()==ordinary,"cancelled callback published");
    check(cancellable.bind(path,4,1)==2&&execute(cancellable)==4,"admission after cancellation failed");
    std::cout<<"actual elapsed timeout and cooperative stop: unchanged HEAD, subsequent edit accepted\n";
}
void reentry_and_cas(){
    VersionStore* store=nullptr;
    VersionStore nested(graph(),{"reentry",[&](const auto& c,const auto&){
        if(c.revision>1){check(store->current()==1&&execute(*store)==1,"read-only reentry deadlocked/wrong HEAD");
            // Inner rejection cannot be hidden by the callback swallowing it.
            expect([&]{store->bind(path,3,1);},"E_VALIDATOR_REENTRY");}
        return true;
    }});store=&nested;
    expect([&]{nested.bind(path,2,1);},"E_VALIDATOR_REENTRY");
    check(nested.current()==1&&nested.live()==1,"nested write published");
    std::latch first_inside(1),release(1);
    std::atomic<int> candidate_checks{0};
    VersionStore s(graph(),{"concurrent",[&](const auto& c,const auto& control){
        if(c.revision>1){++candidate_checks;if(number(c)==2){first_inside.count_down();release.wait();}}control.checkpoint();return true;
    },5s});
    std::string loser;
    std::thread first([&]{try{s.bind(path,2);loser="PUBLISHED";}catch(const Error&e){loser=e.code;}});
    first_inside.wait();
    check(s.current()==1&&execute(s)==1,"candidate visible while validation in progress");
    auto winner=s.bind(path,3); // no explicit expected: still unconditional CAS
    auto winner_envelope=s.export_snapshot();
    release.count_down();first.join();
    check(winner==2&&loser=="E_VERSION"&&candidate_checks==2&&execute(s)==3&&s.live()==2&&s.export_snapshot()==winner_envelope,"late validator CAS overwrote concurrent HEAD");
    std::cout<<"read-only callback reentry works, swallowed mutation rejects; two real concurrent candidates both validated, only CAS winner published\n";
}
void inventory(){
    std::ifstream file("examples/validator_inventory.json");std::stringstream data;data<<file.rdbuf();
    check(bool(file),"missing inventory fixture");auto source=parse(data.str());
    auto policy=registered_validator("inventory-capacity-v1");
    VersionStore store(source,policy);auto initial=store.export_snapshot();
    const Json::Array cap{"defs","reserve","body",0,"value","value"};
    expect([&]{store.bind(cap,9,1);},"E_VALIDATOR_REJECT");
    expect([&]{store.bind(cap,3,1);},"E_VALIDATOR_REJECT");
    check(store.export_snapshot()==initial,"invalid stock candidate leaked");
    // The exact same cap9 is structurally valid and executes absent the
    // independent policy. This is a genuine business-only negative control.
    VersionStore no_policy(source);no_policy.bind(cap,9,1);
    auto p=no_policy.pin();auto invalid=VM(p.program).call("reserve",{{"stock",Value::i64(9)},{"requested",Value::i64(9)}});
    check(invalid.as_record().at("accepted").as_bool(),"business negative was not actually executable");
    check(store.bind(cap,4,1)==2,"legitimate policy-compliant change rejected");
    auto accepted=store.export_snapshot();
    auto revived=VersionStore::restore_snapshot(accepted,registered_validator("inventory-capacity-v1"));
    check(revived->export_snapshot()==accepted,"inventory revalidation mismatch");
    std::cout<<"inventory: actual finite native business oracle 143 input pairs per accepted candidate, cap6->4 accepted, cap9 and cap3 rejected despite well typed code\n";
}
}
int main(){try{basic();timeout_cancel();reentry_and_cas();inventory();return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
