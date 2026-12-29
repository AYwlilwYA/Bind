// New narrow source-built launcher; original Wave1 independent verifier and
// JSON implementation unchanged. No source Lower or evaluator linked.
#include "selfhost_ir.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
namespace fs=std::filesystem;
using bind::Json;using O=Json::Object;
int main(int argc,char**argv){
    try{
        if(argc!=3||std::string(argv[1])!="check-ir")throw bind::Error("E_INPUT","check-ir FILE required");
        fs::path p(argv[2]);std::error_code ec;
        if(!fs::is_regular_file(fs::symlink_status(p,ec))||ec)throw bind::Error("E_INPUT","regular checked IR file required");
        constexpr size_t CAP=4u*1024u*1024u;
        auto size=fs::file_size(p,ec);if(ec||size>CAP)throw bind::Error("E_RESOURCE","bounded checked IR file required");
        std::ifstream f(p,std::ios::binary);if(!f)throw bind::Error("E_IO","cannot open checked IR");
        std::string data;char buf[16384];while(f){f.read(buf,sizeof(buf));auto n=size_t(f.gcount());if(n>CAP-data.size())throw bind::Error("E_RESOURCE","checked IR bytes exceed cap");data.append(buf,n);}
        if(f.bad()||data.size()!=size)throw bind::Error("E_IO","checked IR read differs from file size");
        auto program=bind::load_selfhost_ir(bind::parse(data));
        std::cout<<bind::dump(O{{"ok",true},{"status","checked"},{"source_kind","source_built_wave1_independent_ir"},{"entry",program.functions.at(program.entry).id},{"functions",int64_t(program.functions.size())},{"imports",int64_t(program.imports.size())}})<<"\n";return 0;
    }catch(const bind::Error&e){std::cout<<bind::dump(O{{"ok",false},{"code",e.code},{"message",e.what()},{"path",e.path}})<<"\n";return 1;}
    catch(const std::exception&e){std::cout<<bind::dump(O{{"ok",false},{"code","E_IR"},{"message",e.what()}})<<"\n";return 1;}
}
