#include "stdlib_cli_host.hpp"
#include "vm.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
using namespace bind;
namespace fs=std::filesystem;
void check(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
template<class F> void expect(F&& f,std::string_view code){try{f();}catch(const Error&e){if(e.code==code)return;throw;}throw std::runtime_error("missing expected error");}
Json package(std::string file){std::ifstream in("stdlib/"+file);std::stringstream s;s<<in.rdbuf();return parse(s.str());}
int main(){try{
    char path[]="./cli-host-test-XXXXXX";auto* d=mkdtemp(path);check(d,"mkdtemp");const fs::path dir=d;
    struct Clean {fs::path dir;~Clean(){std::error_code e;fs::remove_all(dir,e);}} clean{dir};
    const auto input=dir/"input",output=dir/"output",existing=dir/"existing",fifo=dir/"fifo",symlink=dir/"symlink";
    {std::ofstream f(input,std::ios::binary);const unsigned char bytes[]={0,255,17,128,1};f.write(reinterpret_cast<const char*>(bytes),5);}
    {std::ofstream f(existing);f<<"untouched";}
    check(::mkfifo(fifo.c_str(),0600)==0,"mkfifo");fs::create_symlink("input",symlink);
    expect([&]{make_cli_hosts(false,false,false,input.string(),output.string());},"E_INPUT");
    expect([&]{make_cli_hosts(false,true,false,fifo.string(),output.string());},"E_IO");
    expect([&]{make_cli_hosts(false,true,false,symlink.string(),output.string());},"E_IO");
    check(!fs::exists(output),"unauthorized/nonregular setup created output");
    expect([&]{make_cli_hosts(false,true,false,input.string(),existing.string());},"E_IO");
    {std::ifstream f(existing);std::string v;f>>v;check(v=="untouched","existing output overwritten");}
    auto registry=make_cli_hosts(true,true,true,input.string(),output.string());
    auto p=std::make_shared<const Program>(lower(link_bundle(Json::Object{{"schema","bind-bundle-v1"},{"entry",Json::Object{{"package","stdlib-demo"},{"version","1"},{"def","copy"}}},
       {"packages",Json::Array{package("demo.app@1.json"),package("Bind.IO@1.json")}}})));
    {VM vm(p,{},nullptr,1,{}, {},registry);auto value=vm.call();check(value.as_record().at("written").as_i64()==5,"authorized actual file write");}
    {std::ifstream f(output,std::ios::binary);std::string bytes((std::istreambuf_iterator<char>(f)),{});check(bytes.size()==5&&static_cast<unsigned char>(bytes[1])==255&&static_cast<unsigned char>(bytes[3])==128,"actual output mismatch");}
    check(bind_std_host_live_streams()==0,"CLI helper leaked handle");
    registry.reset(); // RAII closes host's duplicated endpoint descriptors
    check(bind_std_host_configure(-1,-1)==BC_BAD_ARGUMENT,"CLI host shutdown not permanent");
    std::cout<<"CLI host helper: no authority / FIFO / symlink / existing output reject; exact new file 5 bytes with grant, shutdown passed\n";
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
