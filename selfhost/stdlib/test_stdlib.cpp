#include "vm.hpp"
#include "scheduler.hpp"
#include "ffi.hpp"
#include "stdlib_host.h"
#include "stdlib_cpp_provider.hpp"
#include <fstream>
#include <sstream>
#include <iostream>
#include <fcntl.h>
#include <unistd.h>
using namespace bind;
namespace {
void check(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
template<class F> void expect(F&& f,std::string_view code){try{f();}catch(const Error&e){if(e.code==code)return;throw std::runtime_error("expected "+std::string(code)+", got "+e.code+": "+e.what()+" at "+e.path);}throw std::runtime_error("missing error "+std::string(code));}
Json read(const char* name){std::ifstream f(std::string("stdlib/")+name);check(bool(f),"missing stdlib file");std::stringstream ss;ss<<f.rdbuf();return parse(ss.str());}
Json bundle(std::string entry){return Json::Object{
    {"schema","bind-bundle-v1"},{"entry",Json::Object{{"package","stdlib-demo"},{"version","1"},{"def",entry}}},
    {"packages",Json::Array{read("demo.app@1.json"),read("Bind.Std@1.json"),read("Bind.Native@1.json"),read("Bind.IO@1.json"),read("Bind.Cpp@1.json")}}};}
std::shared_ptr<const Program> program(std::string entry){return std::make_shared<const Program>(lower(link_bundle(bundle(entry))));}
Value run(std::string entry,const Arguments& args={},std::shared_ptr<HostRegistry> hosts={}){return VM(program(entry),{},nullptr,1,{}, {},hosts).call({},args);}
Json success(Json v){return Json::Object{{"ok",true},{"value",std::move(v)},{"error",""}};}
Json error(std::string e){return Json::Object{{"ok",false},{"value",Json()},{"error",e}};}
void pure(){
    auto result=to_json(run("main",{{"x",Value::i64(12)},{"message",Value::text("你好🙂")}}));
    Json expected=Json::Object{
     {"gcd",success(6)},{"clamp",success(12)},{"division",success(Json::Object{{"quotient",-2},{"remainder",-1}})},
     {"overflow",error("i64 overflow")},{"length",3},{"prefix",true},{"part","好🙂"},{"joined","甲/乙/丙"},{"roundtrip","你好🙂"},
     {"reverse",Json::Array{2,255,0}},{"invalid_bytes",false},{"updated",Json::Object{{"a",1},{"b",12}}},{"keys",Json::Array{"a","z"}},
     {"option",4},{"missing",Json::Object{{"present",false},{"value",Json()}}},{"sum",6},{"appended",Json::Array{1,2,12}},
     {"decoded",Json::Object{{"message","你好🙂"},{"x",12}}},{"random",success(Json::Object{{"seed",48271},{"value",48271}})},
     {"cell",13},{"test",success(true)},{"log",Json::Object{{"level","info"},{"message","你好🙂"},{"data",12}}},
     {"buffer",success(Json::Object{{"chunk",Json::Array{1,2,3}},{"rest",Json::Array{4}}})}};
    if(result!=expected){std::cerr<<"actual="<<dump(result)<<"\nexpected="<<dump(expected)<<"\n";throw std::runtime_error("stdlib pure expected mismatch");}
    auto broken=bundle("main");broken.at("packages").as_array()[1].at("version")="2";
    expect([&]{link_bundle(broken);},"E_LINK");
    broken=bundle("main");broken.at("packages").as_array()[1].at("exports")=Json::Array{};
    expect([&]{link_bundle(broken);},"E_LINK");
    expect([&]{run("main",{{"x",Value::text("12")},{"message",Value::text("你好🙂")}});},"E_TYPE");
    sched::Scheduler virtual_clock(program("virtual"));
    check(virtual_clock.call().as_i64()==0,"virtual scheduler time not zero");
    std::cout<<"stdlib package multi-module exact "<<expected.as_object().size()<<" outputs, version+visibility+type reject, actual virtual scheduler time\n";
}
void native_cpp(){
    expect([&]{run("native",{{"x",Value::i64(12)}});},"E_FFI_DENIED");
    auto c=HostRegistry::with_builtin_c();
    check(to_json(run("native",{{"x",Value::i64(12)}},c))==parse(R"({"sum":17,"counter":15,"reverse":[2,255,0]})"),"BindC actual");
    check(bind_builtin_c_live_counters()==0,"native counter leaked");
    expect([&]{run("cpp",{{"x",Value::i64(-123)}},c);},"E_FFI_DENIED");
    auto cpp=std::make_shared<HostRegistry>();
    cpp->grant(bind_std_cpp_v1,{"format_i64","join_bytes"});
    auto result=to_json(run("cpp",{{"x",Value::i64(-123)}},cpp));
    check(result==parse(R"({"formatted":"-123","joined":[45,49,50,51,0,255]})"),"real C++ bytes adapter");
    Value::List l(40000,Value::i64(1));
    auto val=Value::list(l);expect([&]{run("cpp_overflow",{{"left",val},{"right",val}},cpp);},"E_FFI_CALL"); // catches actual C++ length_error
    auto malformed=bind_std_cpp_v1;malformed.abi_version++;
    expect([&]{auto x=std::make_shared<HostRegistry>();x->grant(malformed,{"format_i64"});},"E_FFI_ABI");
    auto bad=link_bundle(bundle("cpp"));for(auto& [id,imp]:bad.at("imports").as_object())if(imp.at("operation")==Json("format_i64")){imp.at("version")="2";}
    expect([&]{VM(std::make_shared<const Program>(lower(bad)),{},nullptr,1,{}, {},cpp).call({},{{"x",Value::i64(1)}});},"E_FFI_DENIED");
    std::cout<<"actual BindC and C++ standard library machine code through exact capability grants; no-grant/version/ABI failure/exception contained\n";
}
struct Temp {
    int fd=-1;
    Temp(){char path[]="/tmp/bind-stdlib-XXXXXX";fd=mkstemp(path);check(fd>=0,"mkstemp");::unlink(path);}
    ~Temp(){if(fd>=0)::close(fd);}
};
void io(){
    Temp in,out;const unsigned char input[]={0,255,17,128,1};
    check(::write(in.fd,input,sizeof input)==(ssize_t)sizeof input&&::lseek(in.fd,0,SEEK_SET)==0,"seed temp input");
    int pipefd[2];check(::pipe(pipefd)==0,"pipe");
    check(bind_std_host_configure(pipefd[0],out.fd)==BC_BAD_ARGUMENT,"nonregular host input accepted");
    ::close(pipefd[0]);::close(pipefd[1]);
    check(bind_std_host_configure(in.fd,out.fd)==BC_OK,"trusted configure regular file");
    check(bind_std_host_configure(in.fd,out.fd)==BC_BAD_ARGUMENT,"host reconfigure allowed");
    expect([&]{run("copy");},"E_FFI_DENIED");
    check(bind_std_host_live_streams()==0&&::lseek(out.fd,0,SEEK_END)==0,"ungranted IO side effect");
    auto registry=std::make_shared<HostRegistry>();
    registry->grant(bind_std_host_v1,{"input","output","read","write","close","monotonic_ms","wall_ms","os_bytes"});
    auto result=to_json(run("copy",{},registry));
    check(result.at("read_first")==Json(Json::Array{0,255,17})&&result.at("read_rest")==Json(Json::Array{128,1})&&
      result.at("eof")==Json(Json::Array{})&&result.at("written")==Json(5),"actual stream result");
    check(result.at("monotonic").as_int()>=0&&result.at("wall").as_int()>int64_t(1700000000000LL)&&result.at("random").as_array().size()==16,"actual clock/random result");
    for(auto& byte:result.at("random").as_array())check(byte.as_int()>=0&&byte.as_int()<=255,"random byte bounds");
    unsigned char got[5]={};check(::lseek(out.fd,0,SEEK_SET)==0&&::read(out.fd,got,sizeof got)==5&&
        std::equal(got,got+5,input)&&::read(out.fd,got,1)==0,"external temp file actual bytes mismatch");
    check(bind_std_host_live_streams()==0,"explicit stream close leaked");
    {
       VM vm(program("open_without_close"),{},nullptr,1,{}, {},registry);check(vm.call().as_bool(),"open");
       check(bind_std_host_live_streams()==1,"actual open stream not tracked");
       vm.collect();check(bind_std_host_live_streams()==0,"GC did not close stream");
    }
    expect([&]{run("random_bad",{},registry);},"E_FFI_CALL");
    expect([&]{run("file_bad_mode",{},registry);},"E_FFI_CALL");
    check(bind_std_host_live_streams()==0,"trap leaked stream");
    bind_std_host_shutdown();expect([&]{run("copy",{},registry);},"E_FFI_CALL");
    std::cout<<"real preopened binary temp-file copy 5 bytes + EOF, clock_gettime/getrandom, explicit close+GC, wrong mode/bound/no-grant/shutdown rejected\n";
}
}
int main(int argc,char** argv){try{
    pure();native_cpp();io();
    if(argc==2){
        std::ifstream f(argv[1]);check(bool(f),"missing translated C++ bundle");std::stringstream ss;ss<<f.rdbuf();
        auto hosts=std::make_shared<HostRegistry>();
        hosts->grant(bind_std_cpp_v1,{"format_i64"});
        auto p=std::make_shared<const Program>(lower(link_bundle(parse(ss.str()))));
        auto actual=VM(p,{},nullptr,1,{}, {},hosts).call({},{{"n",Value::i64(-123)}});
        check(to_json(actual)==Json(Json::Array{45,49,50,51}),"translated C++ source did not run correct actual provider");
        std::cout<<"library-supplied C++ direct-call translation actual native SDK decimal bytes passed\n";
    }
    return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
