#pragma once
// Generic native-runtime support for C++ emitted BY Bind's codegen graph.
// No IR loader, source parser, instruction dispatch or target emission here.
#include "aot_support.hpp"
#include <filesystem>
#include <fstream>

namespace bind::selfhost {
using aot::require;
using Stack=std::vector<Value>;
inline void push(Stack& stack,Value value){require(stack.size()<1'000'000,"E_RESOURCE","operand stack capacity exceeded");stack.push_back(std::move(value));}
inline Value pop(Stack& stack){require(!stack.empty(),"E_RUNTIME","operand stack underflow");auto value=std::move(stack.back());stack.pop_back();return value;}
inline Value top(const Stack& stack){require(!stack.empty(),"E_RUNTIME","operand stack underflow");return stack.back();}
inline std::vector<Value> take(Stack& stack,size_t n){
    require(n<=stack.size(),"E_RUNTIME","operand stack underflow");
    auto first=stack.size()-n;std::vector<Value> values;values.reserve(n);
    for(size_t i=first;i<stack.size();++i)values.push_back(std::move(stack[i]));
    stack.resize(first);return values;
}
inline std::vector<std::string> strings(std::string_view data){
    auto json=parse(data);require(json.is_array(),"E_IR","signature text array expected");
    std::vector<std::string> out;out.reserve(json.as_array().size());
    for(const auto& item:json.as_array()){require(item.is_text(),"E_IR","signature text entry expected");out.push_back(item.as_text());}
    return out;
}
inline std::string read_arguments(const char* path){
    constexpr size_t max=64*1024*1024;
    std::error_code ec;require(std::filesystem::is_regular_file(path,ec),"E_IO","args-file must be regular");
    std::ifstream file(path,std::ios::binary);require(bool(file),"E_IO","cannot open args-file");
    std::string out;char buffer[65536];
    while(file){file.read(buffer,sizeof buffer);auto n=static_cast<size_t>(file.gcount());require(n<=max-out.size(),"E_RESOURCE","args-file exceeds 64 MiB");out.append(buffer,n);}
    require(!file.bad(),"E_IO","args-file read failed");return out;
}
inline int entry(int argc,char** argv,aot::MetadataFactory metadata,aot::ConstantFactory constants,std::vector<aot::NativeFunction> targets,uint32_t max_frames=256){
    // File transport only, necessary when a compiler graph exceeds argv byte
    // limits. The existing native runtime owns value admission and execution.
    if(argc<2||std::string_view(argv[1])!="--args-file")return aot::entry(argc,argv,metadata,constants,std::move(targets),max_frames);
    try{
        require(argc==3||argc==4||(argc==5&&std::string_view(argv[3])=="--budget"),"E_INPUT","usage: artifact --args-file PATH [budget]");
        auto payload=read_arguments(argv[2]);char* args[]={argv[0],payload.data(),argc==3?nullptr:argv[argc-1]};
        return aot::entry(argc==3?2:3,args,metadata,constants,std::move(targets),max_frames);
    }catch(const Error& e){std::cout<<dump(Json::Object{{"ok",false},{"code",e.code},{"path",e.path},{"message",std::string(e.what())},{"steps",0}})<<'\n';return 1;}
    catch(const std::bad_alloc&){std::cout<<"{\"ok\":false,\"code\":\"E_RESOURCE\",\"path\":\"$\",\"message\":\"argument allocation failed\",\"steps\":0}\n";return 1;}
}
} // namespace bind::selfhost
