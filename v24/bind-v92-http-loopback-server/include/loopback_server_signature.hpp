#pragma once
#include "ir.hpp"
namespace bind {
inline bool server_receive_import(const Import&i){return i.package=="Bind.HttpTransport.LoopbackServer"&&i.version=="1"&&i.operation=="receive"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"max"}&&i.param_types==std::vector<Json>{Json("i64")}&&i.returns==Json(Json::Object{{"list","i64"}});}
inline bool server_reply_import(const Import&i){return i.package=="Bind.HttpTransport.LoopbackServer"&&i.version=="1"&&i.operation=="reply"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"bytes"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json("i64");}
inline bool server_import(const Import&i){return server_receive_import(i)||server_reply_import(i);}
inline bool server_program(const Program&p){return p.imports.size()==2&&((server_receive_import(p.imports[0])&&server_reply_import(p.imports[1]))||(server_reply_import(p.imports[0])&&server_receive_import(p.imports[1])));}
}
