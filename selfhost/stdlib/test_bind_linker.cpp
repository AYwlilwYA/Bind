#include "vm.hpp"
#include "ffi.hpp"
#include <fstream>
#include <sstream>
#include <iostream>
using namespace bind;
Json read(std::string s){std::ifstream f(s);if(!f)throw std::runtime_error("no file "+s);std::stringstream ss;ss<<f.rdbuf();return parse(ss.str());}
void check(bool yes,const char* msg){if(!yes)throw std::runtime_error(msg);}
Json bundle(std::string entry){return Json::Object{{"schema","bind-bundle-v1"},{"entry",Json::Object{{"package","stdlib-demo"},{"version","1"},{"def",entry}}},{"packages",Json::Array{read("stdlib/demo.app@1.json"),read("stdlib/Bind.Std@1.json"),read("stdlib/Bind.Native@1.json"),read("stdlib/Bind.IO@1.json"),read("stdlib/Bind.Cpp@1.json")}}};}
int main(){try{
    auto linker=std::make_shared<const Program>(lower(read("compiler/linker.json")));
    auto link=[&](const Json& source){return to_json(VM(linker,Limits{80'000'000,8192}).call({},{{"source",from_json(source)}}));};
    for(auto entry:{"main","native","cpp","copy","virtual"}){
        auto input=bundle(entry);auto native=link_bundle(input);auto own=link(input);
        if(own!=native){std::cerr<<"error: "<<(own.contains("ok")?dump(own):"output differs")<<"\n";return 1;}
        std::cout<<entry<<" exact linked graph "<<own.at("defs").as_object().size()<<" defs\n";
        if(std::string(entry)=="main"){
            auto program=std::make_shared<const Program>(lower(own));
            auto value=VM(program).call({},{{"x",Value::i64(12)},{"message",Value::text("你好🙂")}});
            check(value.as_record().at("sum").as_i64()==6,"actual linked application incorrect");
        }
    }
    auto reject=[&](Json input,std::string code){auto result=link(input);if(!result.contains("ok")||result.at("ok")!=Json(false)||result.at("code")!=Json(code)){std::cerr<<dump(result).substr(0,1000)<<"\n";throw std::runtime_error("linker wrong rejection");}};
    auto bad=bundle("main");bad.at("packages").as_array()[1].at("version")="2";reject(bad,"E_LINK");
    bad=bundle("main");bad.at("packages").as_array()[1].at("exports")=Json::Array{};reject(bad,"E_LINK");
    bad=bundle("main");auto copy=bad.at("packages").as_array()[1];bad.at("packages").as_array().push_back(copy);reject(bad,"E_LINK");
    bad=bundle("main");bad.at("packages").as_array()[1].at("version")="latest";reject(bad,"E_LINK");
    bad=bundle("main");bad.at("packages").as_array()[1].at("modules").at("numeric").at("defs").as_object()["num.gcd"]=bad.at("packages").as_array()[1].at("modules").at("numeric").at("defs").at("num.gcd"); // duplicate via new partition
    bad.at("packages").as_array()[1].as_object()["defs"]=Json::Object{{"num.gcd",bad.at("packages").as_array()[1].at("modules").at("numeric").at("defs").at("num.gcd")}};reject(bad,"E_LINK");
    auto opaque=parse(R"({"schema":"bind-bundle-v1","entry":{"package":"opaque","version":"1","def":"main"},"packages":[{"id":"opaque","version":"1","exports":["main"],"defs":{"main":{"params":{},"returns":"any","body":[{"op":"end","value":{"op":"const","value":{"op":"call","target":{"package":"missing","version":"1","def":"x"}}}}]}}}]})");
    check(link(opaque)==link_bundle(opaque),"opaque constant rewritten");
    std::cout<<"independent Bind linker exact graphs + five malformed package controls + opaque data + actual linked VM passed\n";
}catch(const Error& e){std::cerr<<e.code<<" "<<e.what()<<" "<<e.path<<"\n";return 1;}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
