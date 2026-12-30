#pragma once
#include "ir.hpp"
#include <utility>

namespace bind {
// Explicit semantic classification at the failing operation, never a
// global E_* string allowlist. Still an Error for uncaught legacy traps.
enum class FailureDomain { InvalidInput, NumericRange, Bounds, Arithmetic, InvalidEncoding };
struct RecoverableDomainError final : Error {
    FailureDomain domain;
    RecoverableDomainError(FailureDomain d,std::string c,std::string m,std::string p="$")
        :Error(std::move(c),std::move(m),std::move(p)),domain(d){}
};
inline const char* failure_domain_name(FailureDomain d){
    switch(d){
    case FailureDomain::InvalidInput:return "InvalidInput";
    case FailureDomain::NumericRange:return "NumericRange";
    case FailureDomain::Bounds:return "Bounds";
    case FailureDomain::Arithmetic:return "Arithmetic";
    case FailureDomain::InvalidEncoding:return "InvalidEncoding";
    }
    throw Error("E_RUNTIME","unknown recoverable domain");
}
[[noreturn]] inline void domain_fail(FailureDomain d,const char* code,const char* message){
    throw RecoverableDomainError(d,code,message);
}
inline void domain_require(bool ok,FailureDomain d,const char* code,const char* message){
    if(!ok)domain_fail(d,code,message);
}
// A closed pure-operation catalog, not capability or dynamic effect grants.
// Operands are still evaluated using the ordinary checked evaluator first.
inline int attempt_arity(Prim p){
    switch(p){
    case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:
    case Prim::Get:case Prim::Remove:return 2;
    case Prim::Put:case Prim::Slice:return 3;
    case Prim::TextI64:case Prim::BytesText:case Prim::TextJson:return 1;
    default:return -1;
    }
}
inline Json failure_type(){
    return Json::Object{{"record",Json::Object{{"code","text"},{"kind","text"},{"message","text"},{"path","text"},{"detail_path","text"}}}};
}
inline Json attempt_result_type(Json success){
    return Json::Object{{"sum",Json::Object{{"Ok",std::move(success)},{"Error",failure_type()}}}};
}
} // namespace bind
