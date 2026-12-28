// Independently exercise the expired-ancestor rule using the actual C
// provider. No mocked provider, no Python runtime and no business-specific
// logic in Scheduler/VM. The positive control allocates a real C resource.
#include "ffi.hpp"
#include "scheduler.hpp"
#include <iostream>

using namespace bind;
using bind::sched::Scheduler;
static void require(bool ok,const char* what){if(!ok)throw std::runtime_error(what);}

int main(){
    try{
        auto graph=parse(R"({
          "schema":1,"entry":"main",
          "imports":{
            "c.new":{"package":"BindC","version":"1","operation":"counter_new","abi":"bind-c-v1","params":{"initial":"i64"},"returns":{"resource":"BindC.Counter"}},
            "c.close":{"package":"BindC","version":"1","operation":"counter_close","abi":"bind-c-v1","params":{"handle":{"resource":"BindC.Counter"}},"returns":"unit"}
          },
          "defs":{
            "main":{"params":{},"returns":"bool","body":[
              {"op":"wait","event":"late","target":"r"},
              {"op":"end","value":{"op":"call","target":"helper","args":[]}}
            ]},
            "helper":{"params":{},"returns":"bool","body":[
              {"op":"bind","target":"h","value":{"op":"call","target":"c.new","args":[{"port":"initial","value":{"op":"const","value":7}}]}},
              {"op":"bind","target":"done","value":{"op":"call","target":"c.close","args":[{"port":"handle","value":{"op":"ref","id":"h"}}]}},
              {"op":"end","value":{"op":"const","value":true}}
            ]}
          }
        })");
        auto program=std::make_shared<const Program>(lower(graph));
        auto hosts=HostRegistry::with_builtin_c();
        require(bind_builtin_c_live_counters()==0,"unexpected live C resources before test");
        {
            Scheduler s(program,Limits{}, {},1,{},4,hosts);
            auto id=s.submit();s.run(0);s.post(id,"late",Value::unit(),1,5,true);s.run();
            auto r=s.result(id);
            require(r.at("status")==Json("returned")&&r.at("value")==Json(true),"active positive control failed");
            // Exact actual opaque heap resource allocation and native free.
            require(s.heap().allocated()==1,"positive control did not allocate actual C resource");
            require(bind_builtin_c_live_counters()==0,"positive actual C resource not released");
        }
        {
            Scheduler s(program,Limits{}, {},1,{},4,hosts);
            auto id=s.submit();s.run(0);require(s.expire(id,20),"root expiry failed");
            s.post(id,"late",Value::unit(),1,5,true);s.run();
            auto r=s.result(id);
            require(r.at("status")==Json("error")&&r.at("error").at("code")==Json("E_EXPIRED"),
                    "expired ancestor did not reject newly entered helper capability");
            require(s.heap().allocated()==0&&bind_builtin_c_live_counters()==0,
                    "expired root crossed C allocation boundary");
        }
        {
            VM vm(program);
            try{(void)vm.call("helper");throw std::runtime_error("ungranted foreign call accepted");}
            catch(const Error& e){require(e.code=="E_FFI_DENIED","wrong denial code");}
            require(vm.heap().allocated()==0&&bind_builtin_c_live_counters()==0,
                    "ungranted call crossed actual C provider boundary");
        }
        std::cout<<"V1_CAPABILITY_EXPIRY_PASS active_native_alloc=1 expired_native_alloc=0 ungranted_native_alloc=0\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<"FAIL: "<<e.what()<<'\n';return 1;}
}
