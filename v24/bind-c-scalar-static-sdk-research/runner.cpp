#include "ffi.hpp"
#include "selfhost_ir.hpp"
#include "vm.hpp"
#include "digest.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
#include <set>
#include <iterator>
extern "C" const BindCManifest own_scalar_manifest;
extern "C" void own_reference(int64_t,int64_t,uint8_t,int64_t*,uint8_t*);
using namespace bind;
static void need(bool x,const char* m){if(!x)throw std::runtime_error(m);}
static std::string read_exact(const char* p,std::string_view expected) {
    std::ifstream f(p,std::ios::binary);need(bool(f),"open input");std::string s((std::istreambuf_iterator<char>(f)),{});need(s.size()<=1024*1024&&sha256_bytes(s)==expected,"input pin");return s;
}
static void preflight(const Program& p,const HostRegistry& h){
    for(const auto& i:p.imports)h.require_import(i);
}
static void denied(const Program& p,const HostRegistry& h,const char* code){
    bool got=false;try{preflight(p,h);}catch(const Error& e){got=e.code==code;}
    need(got,"expected registry denial");
}
static void shape(const Program& p){
    need(p.source_schema==1&&p.functions.size()==1&&p.imports.size()==2&&p.functions.at(p.entry).id=="evaluate","exact original shape");
    auto& f=p.functions.at(p.entry);
    need(f.effect_mask==EffectForeign&&!f.requires_atomic&&p.constraints.empty()&&p.atomic_regions.empty(),"actual external effect");
    std::size_t n=0;
    for(auto& i:f.code)if(i.op==Op::ForeignCall)++n;
    need(n==2,"two actual foreign operations");
    std::set<std::string> names;
    for(auto& i:p.imports){need(i.package=="Bind.Research.CScalar"&&i.version=="1"&&i.abi=="bind-c-v1","exact authority coordinate");names.insert(i.operation);}
    need(names==std::set<std::string>{"select_value","signed_lt"},"exact operations");
}
static Json execute(const std::shared_ptr<const Program>& p,const std::shared_ptr<HostRegistry>& h,const Arguments& a){
    VM vm(p,Limits{15000000,120},{},1,{}, {},h);
    vm.start({},a);auto state=vm.run_slice();std::vector<std::string> observed;
    while(state==VMState::Paused){
        auto& pause=vm.pause();need(pause.kind==PauseKind::ForeignCall,"foreign only");
        observed.push_back(pause.text);vm.execute_foreign();state=vm.run_slice();
    }
    need(state==VMState::Returned&&observed==std::vector<std::string>{"select_value","signed_lt"},"actual foreign execution and order");
    return Json::Object{{"value",to_json(vm.result())},{"steps",Json(int64_t(vm.steps()))},{"peak",Json(int64_t(vm.peak_frames()))},{"foreign_calls",Json::Array{observed[0],observed[1]}}};
}
int main(int argc,char** argv){try{
    need(argc==5,"source / exact checked IR / IR SHA / cases");
    const auto raw=read_exact(argv[1],"3ca7a5390415381dd7748899ab169a7967a404e7a5408f1b91da9167b325bbdd");
    const auto ir=read_exact(argv[2],argv[3]);
    const auto model=read_exact(argv[4],"481a7004eb32e36e624b67dd544293c3430a31bb61d3a46d6e7731cde9de7241");
    auto source=std::make_shared<const Program>(lower(parse(raw)));
    need(describe(*source)==parse(ir),"original source lowering must exactly match actual independent IR");
    auto independent=std::make_shared<const Program>(load_selfhost_ir(parse(ir)));
    shape(*source);shape(*independent);
    HostRegistry empty;denied(*source,empty,"E_FFI_DENIED");denied(*independent,empty,"E_FFI_DENIED");
    HostRegistry partial;partial.grant(own_scalar_manifest,{"select_value"});denied(*source,partial,"E_FFI_DENIED");
    auto h=std::make_shared<HostRegistry>();h->grant(own_scalar_manifest,{"select_value","signed_lt"});preflight(*source,*h);preflight(*independent,*h);
    bool wrong=false;auto imp=source->imports.front();imp.returns=imp.returns==Json("bool")?Json("i64"):Json("bool");
    try{h->require_import(imp);}catch(const Error& e){wrong=e.code=="E_FFI_SIGNATURE";}
    need(wrong,"wrong return type denied");
    auto& op=own_scalar_manifest.operations[0];need(std::string(op.name)=="select_value","first exact manifest operation");
    BindCArg args[3]{};args[0].kind=BC_I64;args[0].number=7;args[1].kind=BC_BOOL;args[1].number=2;args[2].kind=BC_I64;args[2].number=-4;
    BindCResult result{};result.kind=BC_I64;result.number=123;
    need(op.invoke(args,3,&result)==BC_BAD_ARGUMENT&&result.number==123,"noncanonical bool must not change result");
    args[1].number=1;need(op.invoke(args,2,&result)==BC_BAD_ARGUMENT&&result.number==123,"wrong arity");
    result.kind=BC_BOOL;need(op.invoke(args,3,&result)==BC_BAD_ARGUMENT&&result.number==123,"wrong output kind");
    result.kind=BC_I64;args[0].kind=BC_BOOL;need(op.invoke(args,3,&result)==BC_BAD_ARGUMENT&&result.number==123,"wrong input kind");
    std::cout<<dump(Json::Object{{"control","empty-source/ir and partial denial; wrong signature; four adapter refusals"},{"ok",true}})<<"\n";
    size_t n=0;
    auto model_json=parse(model);
    for(const auto& row:model_json.as_array()){
        auto& j=row.at("args");Arguments a;for(auto& [k,v]:j.as_object())a.emplace(k,from_json(v));
        int64_t selected=0;uint8_t less=0;own_reference(j.at("left").as_int(),j.at("right").as_int(),j.at("choose").as_bool()?1:0,&selected,&less);
        need(less<=1,"C reference bool");Json cv=Json::Object{{"selected",Json(selected)},{"less",Json(less!=0)}};
        auto s=execute(source,h,a),i=execute(independent,h,a);need(s==i&&s.at("value")==row.at("expected")&&cv==row.at("expected"),"actual source/IR/C/model mismatch");
        std::cout<<dump(Json::Object{{"index",Json(int64_t(n++))},{"args",j},{"source",s},{"ir",i},{"ordinary_c",cv}})<<"\n";
    }
    need(n==162,"exact number of independently frozen cases");
    std::cout.flush();need(bool(std::cout),"output failed");return 0;
}catch(const Error& e){std::cerr<<e.code<<": "<<e.what()<<"\n";return 1;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
