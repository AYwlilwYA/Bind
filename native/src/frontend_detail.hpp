#pragma once
#include "ir.hpp"
namespace bind {
namespace {
using A = Json::Array;
using O = Json::Object;
constexpr size_t MAX_BYTES=64u*1024*1024, MAX_NODES=2000000, MAX_DEPTH=160;
[[noreturn]] void fail(std::string code, std::string m, const std::string& p="$") {
    throw Error(std::move(code),std::move(m),p);
}
void need(bool ok, std::string code, std::string m, const std::string& p="$") {
    if(!ok) fail(std::move(code),std::move(m),p);
}
void valid_utf8(std::string_view s,const std::string& p) {
    for(size_t i=0;i<s.size();) {
        unsigned c=(unsigned char)s[i++]; if(c<0x80) continue;
        unsigned n=0, v=0, min=0;
        if(c>=0xc2&&c<=0xdf){n=1;v=c&31;min=0x80;}
        else if(c>=0xe0&&c<=0xef){n=2;v=c&15;min=0x800;}
        else if(c>=0xf0&&c<=0xf4){n=3;v=c&7;min=0x10000;}
        else fail("E_SCHEMA","invalid UTF-8",p);
        need(i+n<=s.size(),"E_SCHEMA","truncated UTF-8",p);
        while(n--) {unsigned x=(unsigned char)s[i++];need((x&0xc0)==0x80,"E_SCHEMA","invalid UTF-8 continuation",p); v=(v<<6)|(x&63);}
        need(v>=min&&v<=0x10ffff&&!(v>=0xd800&&v<=0xdfff),"E_SCHEMA","invalid Unicode scalar",p);
    }
}
struct Size {size_t n=0,b=0;};
void bump(Size& z,size_t n,size_t b,const std::string& p,size_t mn=MAX_NODES,size_t mb=MAX_BYTES){
    need(n<=mn-z.n&&b<=mb-z.b,"E_RESOURCE","logical JSON/type resource limit",p);z.n+=n;z.b+=b;
}
void measure(const Json& j,Size& z,const std::string& p,size_t d=0,size_t mn=MAX_NODES,size_t mb=MAX_BYTES){
    need(d<=MAX_DEPTH,"E_RESOURCE","logical JSON/type depth limit",p);
    bump(z,1,8,p,mn,mb);
    if(j.is_text()){valid_utf8(j.as_text(),p);bump(z,0,j.as_text().size(),p,mn,mb);}
    else if(j.is_array()) for(auto& x:j.as_array())measure(x,z,p,d+1,mn,mb);
    else if(j.is_object())for(auto&[k,x]:j.as_object()){valid_utf8(k,p);bump(z,1,8+k.size(),p,mn,mb);measure(x,z,p,d+1,mn,mb);}
}
} // namespace
} // namespace bind
