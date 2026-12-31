/* Exact original static HostRegistry embedding, not a dynamic provider loader. */
#include "ffi.hpp"
#include "selfhost_ir.hpp"
#include "vm.hpp"
#include "digest.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
#include <set>
extern "C" const BindCManifest own_scalar_manifest;
using namespace bind;
static void need(bool x,const char* m){if(!x)throw std::runtime_error(m);}
static std::string read_exact(const char* p,const char* expected) {
    std::ifstream f(p,std::ios::binary);need(bool(f),"input open");
    std::string s((std::istreambuf_iterator<char>(f)),{});need(s.size()<=1024*1024&&sha256_bytes(s)==expected,"exact input hash");return s;
}
int main(int argc,char** argv){try{
    need(argc>=8&&argc<=12,"source/sourceSHA/IR/IRSHA/route/args/argsSHA/[explicit grant operations]");
    const auto raw=read_exact(argv[1],argv[2]), ir=read_exact(argv[3],argv[4]), args=read_exact(argv[6],argv[7]);std::string route=argv[5];need(route=="source"||route=="ir","one exact route");
    const auto source=std::make_shared<const Program>(lower(link_bundle(parse(raw))));
    need(describe(*source)==parse(ir),"original source checked transport parity");
    const auto independent=std::make_shared<const Program>(load_selfhost_ir(parse(ir)));
    auto p=route=="source"?source:independent;
    auto& root=p->functions.at(p->entry);need(p->source_schema==1&&root.effect_mask==EffectForeign&&!root.requires_atomic&&p->constraints.empty()&&p->atomic_regions.empty(),"original external-only program");
    std::set<std::string> required;for(auto& i:p->imports){
        need(i.abi=="bind-c-v1"&&i.package==own_scalar_manifest.package&&i.version==own_scalar_manifest.version,"only exact static provider");
        need(required.insert(i.operation).second,"no duplicate imported authority");
    }
    need(!required.empty()&&required.size()<=4,"bounded exact import scope");
    std::set<std::string> grants;for(int i=8;i<argc;++i)need(required.contains(argv[i])&&grants.emplace(argv[i]).second,"explicit unique reviewed grant only");
    auto registry=std::make_shared<HostRegistry>();if(!grants.empty())registry->grant(own_scalar_manifest,grants);
    // Entire checked program preflight before any foreign call or VM execution.
    for(auto& i:p->imports)registry->require_import(i);
    auto j=parse(args);need(j.is_object(),"typed argument object");Arguments a;for(auto&[name,value]:j.as_object())a.emplace(name,from_json(value));
    VM vm(p,Limits{15000000,120},{},1,{}, {},registry);vm.start({},a);auto state=vm.run_slice();Json::Array observed;
    while(state==VMState::Paused){
        auto& pause=vm.pause();need(pause.kind==PauseKind::ForeignCall,"foreign only");observed.emplace_back(pause.text);vm.execute_foreign();state=vm.run_slice();
    }
    if(vm.trap())throw *vm.trap();
    need(state==VMState::Returned,"root did not return");
    Json::Array approved;for(auto& g:grants)approved.emplace_back(g);
    std::cout<<dump(Json::Object{{"ok",true},{"route",route},{"entry",root.id},{"effect_mask",Json(int64_t(root.effect_mask))},{"operations_granted",std::move(approved)},{"observed_foreign_calls",std::move(observed)},{"steps",Json(int64_t(vm.steps()))},{"peak_frames",Json(int64_t(vm.peak_frames()))},{"value",to_json(vm.result())}})<<"\n";
    std::cout.flush();need(bool(std::cout),"output failure after execution");return 0;
}catch(const Error& e){std::cout<<dump(Json::Object{{"ok",false},{"code",e.code},{"error",e.what()}})<<"\n";return 1;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
