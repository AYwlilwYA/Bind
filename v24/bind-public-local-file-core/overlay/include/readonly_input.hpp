#pragma once
#include "ir.hpp"
namespace bind {
// Only one exact ordinary, synchronous byte-input operation. This is a
// semantic profile proof, never a caller host grant or a graph path.
inline bool readonly_input_import(const Import& imp){
    return imp.package=="Bind.StdInput"&&imp.version=="1"&&
           imp.operation=="read_next"&&imp.abi=="bind-c-v1"&&
           imp.ports==std::vector<std::string>{"max"}&&
           imp.param_types==std::vector<Json>{Json("i64")}&&
           imp.returns==Json(Json::Object{{"list","i64"}});
}
inline bool readonly_input_program(const Program& p){
    return p.imports.size()==1&&readonly_input_import(p.imports.front());
}
}
namespace bind {
inline bool output_cursor_import(const Import& i){
 return i.package=="Bind.StdOutput"&&i.version=="1"&&i.operation=="write_next"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"bytes"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json("i64");
}
// Exactly one output and optionally one input; duplicate operations rejected.
inline bool output_cursor_program(const Program& p){
 if(p.imports.empty()||p.imports.size()>2)return false;
 unsigned rd=0,wr=0;for(const auto& i:p.imports){rd+=readonly_input_import(i);wr+=output_cursor_import(i);}
 return wr==1&&rd<=1&&rd+wr==p.imports.size();
}
inline bool pair_input_import(const Import& i){
 return i.package=="Bind.StdInputPair"&&i.version=="1"&&(i.operation=="read_first"||i.operation=="read_second")&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"max"}&&i.param_types==std::vector<Json>{Json("i64")}&&i.returns==Json(Json::Object{{"list","i64"}});
}
inline bool pair_stream_program(const Program& p){
 if(p.imports.size()!=3)return false;
 unsigned first=0,second=0,wr=0;
 for(const auto& i:p.imports){
  if(pair_input_import(i)){first+=i.operation=="read_first";second+=i.operation=="read_second";}
  else if(output_cursor_import(i))++wr;else return false;
 }
 return first==1&&second==1&&wr==1;
}
inline bool cursor_program(const Program& p){return readonly_input_program(p)||output_cursor_program(p)||pair_stream_program(p);}
inline bool output_result_type(const Function& f){
 const auto& t=f.returns;
 return f.type_params.empty()&&!f.typed_exits&&t.is_object()&&t.as_object().size()==1&&t.contains("sum")&&t.at("sum").is_object()&&t.at("sum").as_object().size()==2&&t.at("sum").contains("Ok")&&t.at("sum").contains("Error");
}
}
