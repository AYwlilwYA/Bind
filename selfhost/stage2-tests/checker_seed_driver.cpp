#include "vm.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
#include <cstdlib>
std::string read(const char* p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){
    if(argc<3)return 2;
    try{
        // Only the compiler implementation is seeded by stage0. Input graphs
        // are opaque generic JSON values, never passed to C++ lower().
        auto compiler=std::make_shared<const bind::Program>(bind::lower(bind::parse(read(argv[1]))));
        for(int i=2;i<argc;++i){
            bind::VM vm(compiler,bind::Limits{100'000'000,65536});
            auto source=bind::from_json(bind::parse(read(argv[i])));
            try{
                auto result=vm.call(std::getenv("BIND_ENTRY")?std::getenv("BIND_ENTRY"):"check",{{"source",source}});
                std::cout<<bind::dump(bind::Json::Object{{"input",argv[i]},{"result",bind::to_json(result)},{"steps",int64_t(vm.steps())}})<<"\n";
            }catch(const bind::Error& e){
                std::cout<<bind::dump(bind::Json::Object{{"input",argv[i]},{"trap",e.code},{"message",e.what()},{"path",e.path},{"steps",int64_t(vm.steps())}})<<"\n";
            }
        }
    }catch(const bind::Error& e){std::cerr<<e.code<<" "<<e.path<<" "<<e.what()<<"\n";return 1;}
}
