#pragma once
#include "ir.hpp"
#include "loopback_sequence_signature.hpp"
namespace bind {
inline bool snapshot_session_import(const Import&i){return i.package=="Bind.DB.SnapshotSession"&&i.version=="1"&&(i.operation=="execute"||i.operation=="query"||i.operation=="publish")&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"request"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json(Json::Object{{"list","i64"}});}
inline unsigned snapshot_role_bits(const Program&p){
 unsigned seen=0;
 for(const auto&i:p.imports){
  unsigned bit=sequence_receive_import(i)?1:sequence_reply_import(i)?2:snapshot_session_import(i)?(i.operation=="execute"?4:i.operation=="query"?8:16):0;
  if(!bit||(seen&bit))return 0;seen|=bit;
 }
 return seen;
}
inline bool snapshot_session_readonly(const Program&p){auto b=snapshot_role_bits(p);return b==8||b==11;}
inline bool snapshot_session_http(const Program&p){auto b=snapshot_role_bits(p);return b==11||b==31;}
inline bool snapshot_session_program(const Program&p){auto b=snapshot_role_bits(p);return b==8||b==11||b==28||b==31;}
}
