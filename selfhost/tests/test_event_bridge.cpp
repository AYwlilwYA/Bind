#include "event_bridge.hpp"
#include "scheduler.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
#include <thread>
#include <latch>
using namespace bind;using namespace bind::sched;
using J=Json;using O=Json::Object;using A=Json::Array;
namespace {
size_t checks=0;
void check(bool ok,const char* message){++checks;if(!ok)throw std::runtime_error(message);}
template<class F>void trap(F f,const char* code){try{f();throw std::runtime_error("expected trap");}
    catch(const Error& e){check(e.code==code,("wrong code "+e.code+" expected "+code).c_str());}}
std::shared_ptr<const Program> program(J json){return std::make_shared<const Program>(lower(json));}
std::shared_ptr<const Program> fixture(){
    std::ifstream f("examples/native_callback.json");
    std::stringstream text;text<<f.rdbuf();
    if(!f)throw std::runtime_error("missing callback graph");
    return program(parse(text.str()));
}
Arguments args(int64_t input=7,int64_t timeout=10){return {{"input",Value::i64(input)},{"timeout",Value::i64(timeout)}};}
J event(int64_t x){return O{{"status","event"},{"value",x}};}
J timeout(){return O{{"status","timeout"},{"value",nullptr}};}
int64_t stat(Scheduler& s,std::string_view key){return s.callback_stats().at(key).as_int();}
J waiting(std::string event){
    return O{{"schema",1},{"entry","main"},{"defs",O{{"main",O{
        {"params",O{}},{"returns","any"},{"body",A{O{{"op","wait"},{"event",event},{"target","r"}},
                                                   O{{"op","end"},{"value",O{{"op","ref"},{"id","r"}}}}}}
    }}}}};
}
BindEventEnvelope envelope(const CallbackTicket& t,const std::string& payload){
    return {t.token,t.context,t.revision,t.event.data(),t.event.size(),
            reinterpret_cast<const uint8_t*>(payload.data()),payload.size()};
}
void builtin_tests(){
    auto p=fixture();
    {Scheduler s(p);auto root=s.submit("",args());s.run();
     check(s.result(root).at("error").at("code")==J("E_FFI_DENIED"),"ungranted request");
     check(s.callback_stats().at("last_failure").at("path").is_text(),"missing failure path");}
    {Scheduler s(p);grant_builtin_callback(s);auto root=s.submit("",args());s.run();
     check(to_json(s.value(root))==event(21)&&s.result(root).at("time")==J(4),"real C callback value/timing");
     check(stat(s,"issued")==1&&stat(s,"accepted")==1&&stat(s,"delivered")==1&&stat(s,"live")==0,"one-shot stats");}
    {Scheduler s(p);grant_builtin_callback(s);auto root=s.submit("",args(7,1));s.run();
     check(to_json(s.value(root))==timeout()&&s.result(root).at("time")==J(1),"late callback cannot resurrect");
     check(stat(s,"accepted")==1&&stat(s,"delivered")==0&&stat(s,"dropped")==1&&stat(s,"pending")==0,"late cleanup");}
    {Scheduler s(p);grant_builtin_callback(s);auto root=s.submit("",args());s.cancel_at(root,2);s.run();
     check(s.result(root).at("status")==J("cancelled")&&stat(s,"delivered")==0&&stat(s,"dropped")==1,"cancelled callback cleanup");}
    {Scheduler s(p);grant_builtin_callback(s);auto root=s.submit("cross",args());s.run();
     check(to_json(s.value(root))==J(O{{"inner",event(21)},{"outer",timeout()}}),"callback routed to exact nested context");}
    {Scheduler s(p);grant_builtin_callback(s);auto root=s.submit("",args(INT64_MAX,10));s.run();
     check(s.result(root).at("error").at("code")==J("E_OVERFLOW")&&stat(s,"accepted")==0&&stat(s,"live")==0,"overflow C callback");}
    {Scheduler s(p);grant_builtin_callback(s);auto root=s.submit("",args());
     trap([&]{s.post(root,"@callback/builtin-c.i64",Value::i64(999));},"E_CAPABILITY");
     s.run();check(to_json(s.value(root))==event(21),"forged public post not accepted");
    }
}
void typed_sdk_tests(){
    // Generic platform capability: unlike the builtin i64 request, this
    // authorizes a structured callback payload on a named context.
    auto p=program(waiting("@callback/platform.data"));Scheduler s(p,{},nullptr,23);
    auto bridge=s.callback_bridge();bridge->grant("platform.data",O{{"record",O{{"x","i64"},{"ok","bool"}}}});
    trap([&]{bridge->grant("platform.data","text");},"E_CAPABILITY");
    trap([&]{bridge->grant("bad",J("any"));},"E_CALLBACK_TYPE");
    auto root=s.submit();auto other=s.submit();s.run();
    auto ticket=s.authorize_callback(root,"platform.data",20,2);
    std::string payload="{\"ok\":true,\"x\":9}";
    auto message=envelope(ticket,payload);
    auto forged=message;forged.context=other;
    check(bridge->receive(forged)==BEC_E_IDENTITY,"cross-context admission");
    forged=message;forged.revision=24;
    check(bridge->receive(forged)==BEC_E_IDENTITY,"wrong-version admission");
    forged=message;forged.token.lo^=1;
    check(bridge->receive(forged)==BEC_DENIED,"unknown ticket");
    std::string wrong_name="@callback/other";forged=message;forged.event=wrong_name.data();forged.event_size=wrong_name.size();
    check(bridge->receive(forged)==BEC_E_IDENTITY,"wrong event identity");
    std::string wrong="{\"ok\":7,\"x\":9}";check(bridge->receive(envelope(ticket,wrong))==BEC_E_TYPE,"wrong payload type");
    std::string oversized(65537,' ');check(bridge->receive(envelope(ticket,oversized))==BEC_E_TYPE,"oversize payload rejected before parse");
    check(EventBridge::c_sink(bridge.get(),&message)==BEC_ACCEPTED,"valid generic callback");
    check(bridge->receive(message)==BEC_DUPLICATE,"duplicate callback before drain");
    payload.assign(payload.size(),'!'); // provider transport no longer usable
    s.run();
    auto result=to_json(s.value(root));
    check(result==J(O{{"status","event"},{"value",O{{"ok",true},{"x",9}}}}),"callback payload was detached");
    check(s.result(other).at("status")==J("waiting"),"foreign context stayed waiting");
    s.cancel(other);
    check(stat(s,"delivered")==1&&stat(s,"pending")==0&&stat(s,"live")==0,"typed SDK resources");
}
void atomic_authority_test(){
    auto p=program(parse(R"({"schema":1,"entry":"main","defs":{"main":{
      "params":{},"returns":"bool","body":[
        {"op":"atomic","body":[{"op":"bind","target":"x","value":{"op":"prim","name":"cell_read","args":[{"op":"const","value":"k"}]}}]},
        {"op":"end","value":{"op":"const","value":true}}]}}})"));
    Scheduler s(p);grant_builtin_callback(s);s.cells().create("k",Value::i64(1));
    auto root=s.submit();s.run({},1); // AtomicBegin reached and transaction opened
    trap([&]{s.authorize_callback(root,builtin_callback_id);},"E_ATOMIC");
    s.run();check(s.value(root).as_bool()&&stat(s,"issued")==0,"atomic SDK cannot issue external ticket");
}
void cancellation_deadline_tests(){
    auto p=program(waiting("@callback/builtin-c.i64"));
    {Scheduler s(p);grant_builtin_callback(s);auto b=s.callback_bridge();auto root=s.submit();s.run();auto t=s.authorize_callback(root,builtin_callback_id,10,0);
     std::latch go(1);int ack=-9;std::thread host([&]{go.wait();ack=bind_builtin_event_request_i64(EventBridge::c_sink,b.get(),t.token,t.context,t.revision,7,1);});
     s.cancel(root);go.count_down();host.join();s.run();
     check(ack==BEC_REVOKED&&stat(s,"delivered")==0&&stat(s,"pending")==0,"actual C thread after cancellation rejected");}
    {Scheduler s(p);grant_builtin_callback(s);auto b=s.callback_bridge();auto root=s.submit();s.run();auto t=s.authorize_callback(root,builtin_callback_id,10);
     std::latch go(1);int ack=-9;std::thread host([&]{go.wait();ack=bind_builtin_event_request_i64(EventBridge::c_sink,b.get(),t.token,t.context,t.revision,7,1);});
     go.count_down();s.cancel(root);host.join();s.run();
     check((ack==BEC_ACCEPTED||ack==BEC_REVOKED)&&stat(s,"delivered")==0&&stat(s,"pending")==0,"C callback/cancel race no resurrection");}
    {Scheduler s(p);grant_builtin_callback(s);auto b=s.callback_bridge();auto root=s.submit();s.run();auto t=s.authorize_callback(root,builtin_callback_id,1);
     s.run(2);int ack=bind_builtin_event_request_i64(EventBridge::c_sink,b.get(),t.token,t.context,t.revision,7,0);
     check(ack==BEC_EXPIRED&&stat(s,"delivered")==0,"virtual TTL expired");
     s.cancel(root);}
    {Scheduler s(p);grant_builtin_callback(s);auto b=s.callback_bridge();auto root=s.submit();s.run();auto t=s.authorize_callback(root,builtin_callback_id,10,0,std::chrono::milliseconds(1));
     std::this_thread::sleep_for(std::chrono::milliseconds(20));
     check(bind_builtin_event_request_i64(EventBridge::c_sink,b.get(),t.token,t.context,t.revision,7,0)==BEC_EXPIRED,"wall TTL expired");
     s.cancel(root);}
    {Scheduler s(p);grant_builtin_callback(s);auto b=s.callback_bridge();auto root=s.submit();s.run();auto t=s.authorize_callback(root,builtin_callback_id,10);
     s.expire(root);check(bind_builtin_event_request_i64(EventBridge::c_sink,b.get(),t.token,t.context,t.revision,7,0)==BEC_REVOKED,"explicit expiry revokes callback");
     trap([&]{s.authorize_callback(root,builtin_callback_id);},"E_EXPIRED");s.cancel(root);}
    {std::shared_ptr<EventBridge> b;CallbackTicket t;
     {Scheduler s(p);grant_builtin_callback(s);b=s.callback_bridge();auto root=s.submit();s.run();t=s.authorize_callback(root,builtin_callback_id);}
     check(bind_builtin_event_request_i64(EventBridge::c_sink,b.get(),t.token,t.context,t.revision,7,1)==BEC_REVOKED,"retained C SDK endpoint cannot access destroyed scheduler");}
}
}
int main(){try{builtin_tests();typed_sdk_tests();atomic_authority_test();cancellation_deadline_tests();
    std::cout<<"REAL_C_CALLBACK_PASS checks="<<checks<<" root21@virtual4; cross-thread cancellation, TTL, type, identity and cleanup pass\n";
    return 0;
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<"\n";return 1;}}
