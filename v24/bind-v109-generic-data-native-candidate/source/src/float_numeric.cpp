// Shared numeric semantics for actual prepared Value operations.
// No source generation, no implicit floating coercions, no host decimal parser.
#include "semantic_float.hpp"
#include "value_ops.hpp"
#include "failure_domain.hpp"
#include <bit>
#include <charconv>
#include <limits>

namespace bind {
namespace {
void need(bool b,const char* code,const char* msg){if(!b)throw Error(code,msg);}
struct Format {int fraction,exponent,bias;};
Format format(uint8_t w){
    if(w==32)return {23,8,127};
    if(w==64)return {52,11,1023};
    throw Error("E_TYPE","unsupported floating width");
}
uint64_t ones(unsigned n){return (uint64_t(1)<<n)-1;} // callers constrain n < 64
uint64_t signbit(uint8_t w){return uint64_t(1)<<(w-1);}
struct Parts {bool sign,nan,inf;uint64_t mantissa;int exponent2;};
Parts decode(FixedFloat a){
    auto f=format(a.width);
    auto exponent=(a.bits>>f.fraction)&ones(f.exponent);
    auto tail=a.bits&ones(f.fraction);
    auto sign=bool(a.bits&signbit(a.width));
    if(exponent==ones(f.exponent))return {sign,bool(tail),!tail,0,0};
    if(exponent==0)return {sign,false,false,tail,1-f.bias-f.fraction};
    return {sign,false,false,(uint64_t(1)<<f.fraction)|tail,int(exponent)-f.bias-f.fraction};
}
FixedFloat expect_float(const Value& v){
    need(v.kind()==ValueKind::Float,"E_TYPE","expected exact floating value");
    return v.as_fixed_float();
}
Value qnan(uint8_t w){
    auto f=format(w);
    return Value::fixed_float((ones(f.exponent)<<f.fraction)|(uint64_t(1)<<(f.fraction-1)),w);
}
Value infinity(uint8_t w,bool neg){
    auto f=format(w);
    return Value::fixed_float((neg?signbit(w):0)|(ones(f.exponent)<<f.fraction),w);
}
// Correctly rounded exact nonnegative significand * 2^exp2, with explicit
// sign. No integer->double->float intermediate. Each shift checked first.
// A uint64 source significand has at most 64 bits (Int or decoded binary64).
uint64_t round_shift_even(uint64_t m,int shift){
    if(shift<=0){
        auto n=unsigned(-shift);
        need(n<64&&m<=(UINT64_MAX>>n),"E_RUNTIME","invalid exact float conversion normalization");
        return m<<n;
    }
    if(shift>64)return 0;
    if(shift==64)return m>(uint64_t(1)<<63)?1:0; // half rounds to even zero
    auto n=unsigned(shift);
    uint64_t q=m>>n,rem=m&ones(n),half=uint64_t(1)<<(n-1);
    return q+uint64_t(rem>half||(rem==half&&(q&1)));
}
Value pack_exact(uint8_t w,bool neg,uint64_t m,int exp2){
    const auto f=format(w);
    const auto s=neg?signbit(w):uint64_t(0);
    if(!m)return Value::fixed_float(s,w);
    int e=int(std::bit_width(m))-1+exp2;
    const int emin=1-f.bias,emax=f.bias;
    if(e>emax)return infinity(w,neg);
    int ee=e<emin?emin:e;
    const uint64_t leading=uint64_t(1)<<f.fraction;
    uint64_t rounded=round_shift_even(m,ee-f.fraction-exp2);
    if(rounded==(leading<<1)){rounded>>=1;++ee;}
    if(ee>emax)return infinity(w,neg);
    if(rounded<leading)return Value::fixed_float(s|rounded,w);
    return Value::fixed_float(s|(uint64_t(ee+f.bias)<<f.fraction)|(rounded-leading),w);
}
// The complete arithmetic instruction and MXCSR save/set/restore are one
// volatile asm block. No compiler FP expression, signaling NaN or x87
// intermediate may appear. The existing execution environment is AMD64;
// other hosts fail closed until their exact kernel is separately validated.
// Restore every ambient flag; no C++ exception or call occurs in the block.
#if defined(__x86_64__) && defined(__SSE2__)
struct MxcsrEnvironment {uint32_t saved=0,strict=0x1f80u;};
static_assert(sizeof(MxcsrEnvironment)==8&&sizeof(uint32_t)==4);
#define BIND_F32_ALU(inst) do { \
    MxcsrEnvironment env;uint32_t out; \
    asm volatile("stmxcsr 0(%[base])\n\tldmxcsr 4(%[base])\n\t" \
                 "movd %[left], %%xmm0\n\tmovd %[right], %%xmm1\n\t" inst " %%xmm1, %%xmm0\n\t" \
                 "movd %%xmm0, %[out]\n\tldmxcsr 0(%[base])" \
                 : [out] "=&r"(out), [environment] "+m"(env) \
                 : [base] "r"(&env), [left] "r"(a), [right] "r"(b) \
                 : "xmm0","xmm1","memory"); \
    return out; \
} while(false)
#define BIND_F64_ALU(inst) do { \
    MxcsrEnvironment env;uint64_t out; \
    asm volatile("stmxcsr 0(%[base])\n\tldmxcsr 4(%[base])\n\t" \
                 "movq %[left], %%xmm0\n\tmovq %[right], %%xmm1\n\t" inst " %%xmm1, %%xmm0\n\t" \
                 "movq %%xmm0, %[out]\n\tldmxcsr 0(%[base])" \
                 : [out] "=&r"(out), [environment] "+m"(env) \
                 : [base] "r"(&env), [left] "r"(a), [right] "r"(b) \
                 : "xmm0","xmm1","memory"); \
    return out; \
} while(false)
uint32_t alu32(std::string_view op,uint32_t a,uint32_t b){
    if(op=="add")BIND_F32_ALU("addss");
    if(op=="sub")BIND_F32_ALU("subss");
    if(op=="mul")BIND_F32_ALU("mulss");
    if(op=="div")BIND_F32_ALU("divss");
    throw Error("E_RUNTIME","invalid floating binary operator");
}
uint64_t alu64(std::string_view op,uint64_t a,uint64_t b){
    if(op=="add")BIND_F64_ALU("addsd");
    if(op=="sub")BIND_F64_ALU("subsd");
    if(op=="mul")BIND_F64_ALU("mulsd");
    if(op=="div")BIND_F64_ALU("divsd");
    throw Error("E_RUNTIME","invalid floating binary operator");
}
#undef BIND_F32_ALU
#undef BIND_F64_ALU
#endif
Value binary(std::string_view op,FixedFloat a,FixedFloat b){
    need(float_binary_operator(op),"E_RUNTIME","invalid floating operator");
    need(a.width==b.width,"E_TYPE","floating operands require exact same width");
    if(decode(a).nan||decode(b).nan)return qnan(a.width);
#if defined(__x86_64__) && defined(__SSE2__)
    const uint64_t bits=a.width==32?uint64_t(alu32(op,uint32_t(a.bits),uint32_t(b.bits))):alu64(op,a.bits,b.bits);
    if(decode({bits,a.width}).nan)return qnan(a.width);
    return Value::fixed_float(bits,a.width);
#else
    throw Error("E_TARGET_UNSUPPORTED","floating arithmetic requires verified AMD64 SSE2 kernel");
#endif
}
// Ordered numerical comparisons use exact bit classification, not host
// floating comparison or the structural equality of Value.
Value compare(std::string_view op,FixedFloat a,FixedFloat b){
    need(float_compare_operator(op),"E_RUNTIME","invalid floating comparison");
    need(a.width==b.width,"E_TYPE","floating operands require exact same width");
    if(decode(a).nan||decode(b).nan)return Value::boolean(op=="ne");
    auto mask=signbit(a.width);
    auto am=a.bits&~mask,bm=b.bits&~mask;
    int order=0;
    if(am||bm){
        bool as=bool(a.bits&mask),bs=bool(b.bits&mask);
        if(as!=bs)order=as?-1:1;
        else if(am!=bm)order=((am<bm)!=as)?-1:1;
    }
    if(op=="eq")return Value::boolean(order==0);
    if(op=="ne")return Value::boolean(order!=0);
    if(op=="lt")return Value::boolean(order<0);
    if(op=="le")return Value::boolean(order<=0);
    if(op=="gt")return Value::boolean(order>0);
    return Value::boolean(order>=0);
}
Json actual_numeric_type(const Value& v){
    if(v.kind()==ValueKind::Float)return canonical_float_json(FloatType{v.as_fixed_float().width});
    if(v.kind()==ValueKind::I64||v.kind()==ValueKind::FixedInt){
        auto a=v.as_fixed_int();return integer_json(IntType{a.width,a.is_signed});
    }
    throw Error("E_TYPE","exact numeric operand required");
}
Value cast_numeric(const Value& value,const Json& to,std::string_view mode){
    auto from=actual_numeric_type(value);
    need(numeric_cast_valid(from,to,mode),"E_TYPE","invalid exact numeric conversion");
    auto target_float=float_type(to);auto target_int=integer_type(to);
    if(mode=="bitcast"){
        if(target_float)return Value::fixed_float(value.as_fixed_int().bits,target_float->bits);
        return Value::fixed_int(value.as_fixed_float().bits,target_int->bits,false);
    }
    if(value.kind()!=ValueKind::Float){
        auto n=value.as_fixed_int();bool sign=n.is_signed&&bool(n.bits&(uint64_t(1)<<(n.width-1)));
        // Unsigned magnitude without signed overflow, including I64_MIN.
        auto mag=sign?((~n.bits+uint64_t(1))&integer_bits_mask(n.width)):n.bits;
        return pack_exact(target_float->bits,sign,mag,0);
    }
    auto f=value.as_fixed_float();auto p=decode(f);
    if(target_float){
        const auto w=target_float->bits;
        if(f.width==w)return value;
        if(p.nan)return qnan(w);
        if(p.inf)return infinity(w,p.sign);
        return pack_exact(w,p.sign,p.mantissa,p.exponent2);
    }
    // Float->Int: exact truncation before checking the target interval.
    // Never execute a potentially undefined C/C++ float conversion.
    auto overflow=[](){domain_fail(FailureDomain::NumericRange,"E_OVERFLOW","floating conversion outside integer range");};
    if(p.nan||p.inf)overflow();
    uint64_t magnitude=p.mantissa;
    if(p.exponent2<0){
        int s=-p.exponent2;magnitude=s>=64?0:(magnitude>>unsigned(s));
    }else if(magnitude){
        if(p.exponent2>=64||magnitude>(UINT64_MAX>>unsigned(p.exponent2)))overflow();
        magnitude<<=unsigned(p.exponent2);
    }
    const uint8_t w=target_int->bits;const bool signed_target=target_int->is_signed;
    if(signed_target){
        const uint64_t minmag=uint64_t(1)<<(w-1);
        if(magnitude>(p.sign?minmag:minmag-1))overflow();
    }else if((p.sign&&magnitude)||magnitude>integer_bits_mask(w))overflow();
    const uint64_t n=p.sign?uint64_t(0)-magnitude:magnitude;
    return Value::fixed_int(n&integer_bits_mask(w),w,signed_target);
}
}
Value fixed_float_literal(const Json& literal){
    need(literal.is_object()&&literal.as_object().size()==2&&literal.contains("type")&&literal.contains("bits_hex"),
         "E_TYPE","invalid exact float literal");
    const auto type=float_type(literal.at("type"));
    need(type&&valid_hex_bits(literal.at("bits_hex"),*type),"E_TYPE","invalid float literal type/bits");
    const auto& s=literal.at("bits_hex").as_text();uint64_t n=0;
    auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),n,16);
    need(ec==std::errc{}&&end==s.data()+s.size(),"E_TYPE","invalid float literal bits");
    return Value::fixed_float(n,type->bits);
}
Json inspect_float(const Value& v){
    auto f=expect_float(v);static constexpr char hex[]="0123456789abcdef";
    std::string s(f.width/4,'0');auto n=f.bits;
    for(size_t k=s.size();k>0;--k){s[k-1]=hex[n&15];n>>=4;}
    return Json::Object{{"type",canonical_float_json(FloatType{f.width})},{"bits_hex",std::move(s)}};
}
Value apply_float_instruction(const Instruction& i,const std::vector<Value>& a){
    need(float_operand_op(i.op)&&i.a==0&&i.b==0,"E_RUNTIME","invalid prepared numeric operation");
    const size_t arity=(i.op==Op::FloatUnary||i.op==Op::CastNumeric)?1u:2u;
    need(a.size()==arity,"E_RUNTIME","numeric operand arity");
    const auto expected=normalize_numeric_type(i.checked_operand_type);
    need(!expected.is_null()&&actual_numeric_type(a[0])==expected,"E_TYPE","actual operand differs from checked numeric type");
    if(i.op==Op::CastNumeric)return cast_numeric(a[0],i.literal,i.text);
    auto lhs=expect_float(a[0]);
    if(i.op==Op::FloatUnary){
        need(i.text=="neg","E_RUNTIME","invalid floating unary operator");
        return Value::fixed_float(lhs.bits^signbit(lhs.width),lhs.width);
    }
    auto rhs=expect_float(a[1]);
    if(i.op==Op::FloatCompare)return compare(i.text,lhs,rhs);
    return binary(i.text,lhs,rhs);
}
} // namespace bind
