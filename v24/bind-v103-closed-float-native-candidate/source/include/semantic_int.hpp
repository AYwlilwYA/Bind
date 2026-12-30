#pragma once
#include "ir.hpp"
#include "integer_width.hpp"
#include <optional>

namespace bind {
// One integer identity independent of source edition and carrier. Recognition
// of a type does not mean the current executable profile implements its width.
struct IntType {
    uint8_t bits=0;
    bool is_signed=false;
    friend bool operator==(const IntType&,const IntType&)=default;
};
inline constexpr IntType Int64S{64,true}, Int32S{32,true}, Int32U{32,false};
inline std::optional<IntType> integer_type(const Json& t) {
    if(t==Json("i64"))return Int64S;
    if(!t.is_object()||t.as_object().size()!=3||!t.contains("kind")||
       t.at("kind")!=Json("int")||!t.contains("bits")||!t.contains("signed")||
       !t.at("bits").is_int()||!t.at("signed").is_bool())return std::nullopt;
    auto bits=t.at("bits").as_int();
    if(!valid_integer_width(bits))return std::nullopt;
    return IntType{uint8_t(bits),t.at("signed").as_bool()};
}
inline bool executable_int(IntType t){return valid_integer_width(t.bits);}
// The already published scalar wire and direct ABI remain explicitly old.
// This source-only widening must not auto-admit new widths to old IR.
inline bool legacy_scalar_wire_int(IntType t){return t==Int64S||t==Int32S||t==Int32U;}
inline Json canonical_integer_json(IntType t){
    return Json::Object{{"kind","int"},{"bits",int(t.bits)},{"signed",t.is_signed}};
}
// The existing signed64 spelling is the internal alias for the exact same
// type; no runtime conversion, widening or extra checked instruction.
inline Json integer_json(IntType t){return t==Int64S?Json("i64"):canonical_integer_json(t);}
inline bool canonical_bool(const Json& t){return t==Json(Json::Object{{"kind","bool"}});}
inline bool valid_hex_bits(const Json& v,IntType t) {
    if(!valid_integer_width(t.bits)||!v.is_text()||v.as_text().size()!=size_t(t.bits/4))return false;
    for(char c:v.as_text())if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;
    return true;
}
} // namespace bind
