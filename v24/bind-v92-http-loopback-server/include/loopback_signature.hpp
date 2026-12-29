#pragma once
#include "ir.hpp"
namespace bind {
// One manifest-pinned existing foreign ABI operation. The graph supplies
// bytes only. This is static import/type metadata, never a host grant.
inline bool loopback_import(const Import&i){return i.package=="Bind.HttpTransport.Loopback"&&i.version=="1"&&i.operation=="exchange"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"request"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json(Json::Object{{"list","i64"}});}
inline bool loopback_program(const Program&p){return p.imports.size()==1&&loopback_import(p.imports.front());}
}
