// Independent Stage0-only seed harness. argv[1] is the compiler graph;
// argv[2] is describe(Program) data, NOT a source graph to lower.
#include "vm.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
#include <chrono>
static bind::Json read(const char* path){std::ifstream f(path);std::stringstream ss;ss<<f.rdbuf();return bind::parse(ss.str());}
int main(int n,char**v){try{if(n!=3)return 2;auto p=std::make_shared<const bind::Program>(bind::lower(read(v[1]))); bind::VM vm(p,bind::Limits{1000000000,65536});auto start=std::chrono::steady_clock::now();auto out=vm.call("codegen",{{"ir",bind::from_json(read(v[2]))}});std::cout<<bind::dump(bind::to_json(out))<<'\n';std::cerr<<"steps="<<vm.steps()<<" time_ms="<<std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start).count()<<"\n";return 0;}catch(const bind::Error&e){std::cerr<<e.code<<" "<<e.path<<": "<<e.what()<<"\n";return 1;}}
