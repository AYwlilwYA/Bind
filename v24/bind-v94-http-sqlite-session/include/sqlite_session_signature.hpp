#pragma once
#include "ir.hpp"
#include "loopback_sequence_signature.hpp"
namespace bind {
inline bool sqlite_session_import(const Import&i){return i.package=="Bind.DB.MemorySession"&&i.version=="1"&&(i.operation=="execute"||i.operation=="query")&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"request"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json(Json::Object{{"list","i64"}});}
inline bool sqlite_session_program(const Program&p){return p.imports.size()==2&&sqlite_session_import(p.imports[0])&&sqlite_session_import(p.imports[1])&&p.imports[0].operation!=p.imports[1].operation;}
inline bool sqlite_sequence_program(const Program&p){
 if(p.imports.size()!=4)return false;
 unsigned seen=0;
 for(const auto&i:p.imports){
  unsigned bit=sequence_receive_import(i)?1:sequence_reply_import(i)?2:sqlite_session_import(i)?(i.operation=="execute"?4:8):0;
  if(!bit||(seen&bit))return false;seen|=bit;
 }
 return seen==15;
}
inline bool session_capability_program(const Program&p){return sqlite_session_program(p)||sqlite_sequence_program(p);}
}
