// Actual SDK negative to be compiled/run only after combined build is approved.
// Independently admitted width IR with no Sum/Map/atomic/guard marker must not
// reach a raw SDK native resolver's legacy path merely because no token exists.
#include "vm.hpp"
#include "checked_ir_v5.hpp"
#include "canonical_identity.hpp"
#include "digest.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
using namespace bind;
namespace {
bool invoked=false;
void unexpected_region(NativeFrame&) { invoked=true; }
void check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
}
int main(int argc,char** argv){
    try{
        check(argc==2,"supply exact independently admitted signature-only descriptor");
        std::ifstream f(argv[1]);check(bool(f),"descriptor unavailable");
        auto ir=parse(std::string(std::istreambuf_iterator<char>(f),{}));
        auto digest=sha256_bytes(identity_dump(ir,IdentityProfile::PublicV1));
        check(digest=="e44f3d6761bbd185d7b561e7b16f4e97a1739ca47ab0d86799c8786e8b366068","exact receipt scope");
        auto p=std::make_shared<const Program>(load_checked_ir_v5(ir));
        check(p->source_schema==1&&p->extended_scalar&&!p->extended_sum&&!p->extended_collections&&
              p->constraints.empty()&&p->atomic_regions.empty(),"test must be plain fixed-width v5");
        Arguments args{{"x",Value::fixed_int(UINT64_MAX,64,false)}};
        VM reference(p);
        auto value=reference.call({},args).as_fixed_int();
        check(value.bits==UINT64_MAX&&value.width==64&&!value.is_signed&&reference.steps()==2,"reference identity");
        bool denied=false;
        try{(void)verify_native_v5(ir,digest);}catch(const Error& e){denied=e.code=="E_TARGET_UNSUPPORTED";}
        check(denied,"verified native token unavailable for fixed-width");
        auto plan=std::make_shared<NativeCode>();
        plan->program=p;plan->entries.assign(p->functions.size(),&unexpected_region);
        NativeResolver resolve=[plan](const std::shared_ptr<const Program>& checked)->std::shared_ptr<const NativeCode>{
            check(checked.get()==plan->program.get(),"resolver exact Program");return plan;
        };
        VM candidate(p,{}, {},1,{},resolve);
        denied=false;
        try{candidate.start({},args);}catch(const Error& e){denied=e.code=="E_TARGET_UNSUPPORTED";}
        check(denied&&candidate.state()==VMState::Failed&&candidate.steps()==0&&candidate.native_regions()==0&&!invoked,
              "raw SDK no-token must reject before first native entry");
        std::cout << "{\"ok\":true,\"digest\":\"" << digest << "\",\"reference_steps\":2,\"native_steps\":0,\"native_regions\":0,\"raw_sdk_entry_invoked\":false,\"code\":\"E_TARGET_UNSUPPORTED\"}\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
