#pragma once
#include "ir.hpp"
namespace bind {
inline bool sequence_receive_import(const Import&i){return i.package=="Bind.HttpTransport.LoopbackSequence"&&i.version=="1"&&i.operation=="receive"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"max"}&&i.param_types==std::vector<Json>{Json("i64")}&&i.returns==Json(Json::Object{{"list","i64"}});}
inline bool sequence_reply_import(const Import&i){return i.package=="Bind.HttpTransport.LoopbackSequence"&&i.version=="1"&&i.operation=="reply"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"bytes"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json("i64");}
inline bool sequence_import(const Import&i){return sequence_receive_import(i)||sequence_reply_import(i);}
inline bool sequence_program(const Program&p){return p.imports.size()==2&&((sequence_receive_import(p.imports[0])&&sequence_reply_import(p.imports[1]))||(sequence_reply_import(p.imports[0])&&sequence_receive_import(p.imports[1])));}
}
