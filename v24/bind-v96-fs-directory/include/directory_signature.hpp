#pragma once
#include "ir.hpp"
namespace bind {
// One manifest-pinned existing foreign ABI operation. The graph supplies
// bytes only. This is static import/type metadata, never a host grant.
inline bool directory_import(const Import&i){return i.package=="Bind.FSTransport.Directory"&&i.version=="1"&&i.operation=="list"&&i.abi=="bind-c-v1"&&i.ports==std::vector<std::string>{"marker"}&&i.param_types==std::vector<Json>{Json(Json::Object{{"list","i64"}})}&&i.returns==Json(Json::Object{{"list","i64"}});}
inline bool directory_program(const Program&p){return p.imports.size()==1&&directory_import(p.imports.front());}
}
