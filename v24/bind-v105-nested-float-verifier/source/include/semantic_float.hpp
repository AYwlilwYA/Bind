#pragma once
#include "semantic_int.hpp"

namespace bind {
// Canonical exact representation; no alias/implicit numeric coercion.
// Float and FixedInt share a width concept but not a type or carrier.
struct FloatType {
    uint8_t bits=0;
    friend bool operator==(const FloatType&,const FloatType&)=default;
};
inline std::optional<FloatType> float_type(const Json& t){
    if(!t.is_object()||t.as_object().size()!=2||!t.contains("kind")||
       t.at("kind")!=Json("float")||!t.contains("bits")||!t.at("bits").is_int())return {};
    auto n=t.at("bits").as_int();
    if(n!=32&&n!=64)return {};
    return FloatType{uint8_t(n)};
}
inline Json canonical_float_json(FloatType t){
    return Json::Object{{"kind","float"},{"bits",int(t.bits)}};
}
inline bool valid_hex_bits(const Json& b,FloatType t){
    if((t.bits!=32&&t.bits!=64)||!b.is_text()||b.as_text().size()!=size_t(t.bits/4))return false;
    for(char c:b.as_text())if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;
    return true;
}
inline bool float_operand_op(Op op){
    return op==Op::FloatBinary||op==Op::FloatUnary||op==Op::FloatCompare||op==Op::CastNumeric;
}
inline bool float_numeric_op(Op op){return op==Op::ConstFloat||float_operand_op(op);}
inline bool float_binary_operator(std::string_view op){return op=="add"||op=="sub"||op=="mul"||op=="div";}
inline bool float_compare_operator(std::string_view op){return op=="eq"||op=="ne"||op=="lt"||op=="le"||op=="gt"||op=="ge";}
inline bool contains_float_type(const Json& t){
    if(float_type(t))return true;
    if(!t.is_object())return false;
    // Only type positions; ordinary Const JSON cannot mint a type fact.
    for(auto k:{"list","map","cell"})if(t.contains(k))return contains_float_type(t.at(k));
    for(auto k:{"record","sum"})if(t.contains(k)&&t.at(k).is_object())
        for(const auto& [_,child]:t.at(k).as_object())if(contains_float_type(child))return true;
    if(t.contains("closure")&&t.at("closure").is_object()){
        const auto& c=t.at("closure");
        if(c.contains("returns")&&contains_float_type(c.at("returns")))return true;
        if(c.contains("params")&&c.at("params").is_object())
            for(const auto& [_,child]:c.at("params").as_object())if(contains_float_type(child))return true;
    }
    return false;
}
// Cross-domain casts only. Old integer→integer checked/wrap is unchanged.
inline bool numeric_cast_valid(const Json& from,const Json& to,std::string_view mode){
    auto f=float_type(from),g=float_type(to);
    auto i=integer_type(from),j=integer_type(to);
    if(mode=="rne")return g&&(f||i);
    if(mode=="trunc_checked")return f&&j;
    if(mode=="bitcast")return (f&&j&&!j->is_signed&&f->bits==j->bits)||
                              (i&&!i->is_signed&&g&&i->bits==g->bits);
    return false;
}
inline Json normalize_numeric_type(const Json& t){
    if(auto f=float_type(t))return canonical_float_json(*f);
    if(auto i=integer_type(t))return integer_json(*i);
    return nullptr;
}
} // namespace bind
