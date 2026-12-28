// Independent trusted transport verifier: intentionally no source frontend.
#include "selfhost_ir.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
int main(int n,char**v){try{if(n!=2)return 2;std::ifstream f(v[1]);std::stringstream ss;ss<<f.rdbuf();auto p=bind::load_selfhost_ir(bind::parse(ss.str()));size_t count=0;for(const auto& fn:p.functions)count+=fn.code.size();std::cout<<bind::dump(bind::Json::Object{{"ok",true},{"functions",int64_t(p.functions.size())},{"instructions",int64_t(count)}})<<'\n';return 0;}catch(const bind::Error&e){std::cout<<bind::dump(bind::Json::Object{{"ok",false},{"code",e.code},{"path",e.path},{"message",std::string(e.what())}})<<'\n';return 1;}}
