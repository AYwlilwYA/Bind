#include "ir.hpp"
#include "failure_domain.hpp"
#include "canonical_identity.hpp"
#include <algorithm>
#include <charconv>
#include <limits>
#include <set>
#include <sstream>
#include <utility>

#include "frontend_detail.hpp"
namespace bind {
namespace {
void utf8_append(std::string& s,unsigned c) {
    if(c<0x80)s.push_back(char(c));
    else if(c<0x800){s.push_back(char(0xc0|(c>>6)));s.push_back(char(0x80|(c&63)));}
    else if(c<0x10000){s.push_back(char(0xe0|(c>>12)));s.push_back(char(0x80|((c>>6)&63)));s.push_back(char(0x80|(c&63)));}
    else {s.push_back(char(0xf0|(c>>18)));s.push_back(char(0x80|((c>>12)&63)));s.push_back(char(0x80|((c>>6)&63)));s.push_back(char(0x80|(c&63)));}
}
struct Parser {
    std::string_view s; size_t i=0,nodes=0;
    std::string path() const {return "$@byte:"+std::to_string(i);}
    [[noreturn]] void syntax(std::string m)const{throw RecoverableDomainError(FailureDomain::InvalidInput,"E_SCHEMA",std::move(m),path());}
    [[noreturn]] void number_range(std::string m)const{throw RecoverableDomainError(FailureDomain::NumericRange,"E_TYPE",std::move(m),path());}
    void req(bool b,std::string m){if(!b)syntax(std::move(m));}
    void ws(){while(i<s.size()&&(s[i]==' '||s[i]=='\t'||s[i]=='\r'||s[i]=='\n')) ++i;}
    bool eat(char c){ws();if(i<s.size()&&s[i]==c){++i;return true;}return false;}
    unsigned hex4(){
        req(i+4<=s.size(),"truncated Unicode escape");unsigned x=0;
        for(int j=0;j<4;++j){char c=s[i++];unsigned v=c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:c>='A'&&c<='F'?c-'A'+10:99;req(v<16,"invalid Unicode escape");x=x*16+v;}
        return x;
    }
    std::string str(){
        ws();req(i<s.size()&&s[i++]=='"',"expected string");std::string out;
        while(i<s.size()){
            unsigned char c=s[i++];
            if(c=='"'){valid_utf8(out,path());return out;}
            req(c>=0x20,"raw control in string");
            if(c!='\\'){out.push_back(char(c));continue;}
            req(i<s.size(),"truncated escape"); char e=s[i++];
            switch(e){
                case '"':case '\\':case '/':out.push_back(e);break;
                case 'b':out.push_back('\b');break;case 'f':out.push_back('\f');break;case 'n':out.push_back('\n');break;case 'r':out.push_back('\r');break;case 't':out.push_back('\t');break;
                case 'u': {unsigned x=hex4(); if(x>=0xd800&&x<=0xdbff){req(i+2<=s.size()&&s[i]=='\\'&&s[i+1]=='u',"unpaired surrogate");i+=2;unsigned y=hex4();req(y>=0xdc00&&y<=0xdfff,"unpaired surrogate");x=0x10000+((x-0xd800)<<10)+(y-0xdc00);}
                    req(!(x>=0xdc00&&x<=0xdfff),"unpaired surrogate");utf8_append(out,x);break;}
                default:req(false,"invalid string escape");
            }
        } syntax("unterminated string");
    }
    void tick(){need(++nodes<=MAX_NODES,"E_RESOURCE","JSON logical node limit",path());}
    Json val(size_t depth=0){
        need(depth<=MAX_DEPTH,"E_RESOURCE","JSON depth limit",path());tick();ws();req(i<s.size(),"expected value");
        char c=s[i];
        if(c=='"')return str();
        if(c=='{'){
            ++i;O o;if(eat('}'))return o;
            do {tick();std::string k=str();req(eat(':'),"expected colon");Json v=val(depth+1);
                req(o.emplace(k,std::move(v)).second,"duplicate object key");if(eat('}'))return o;req(eat(','),"expected comma");}while(true);
        }
        if(c=='['){++i;A a;if(eat(']'))return a;do{a.push_back(val(depth+1));if(eat(']'))return a;req(eat(','),"expected comma");}while(true);}
        for(auto [word,v]:std::vector<std::pair<std::string_view,Json>>{{"null",Json{}},{"true",Json(true)},{"false",Json(false)}}){
            if(s.substr(i,word.size())==word){i+=word.size();return v;}
        }
        if(c=='-'||(c>='0'&&c<='9')){
            size_t start=i;
            if(c=='-')++i;
            req(i<s.size()&&s[i]>='0'&&s[i]<='9',"bad number");
            if(s[i]=='0')++i; else while(i<s.size()&&s[i]>='0'&&s[i]<='9')++i;
            if(i<s.size()&&(s[i]=='.'||s[i]=='e'||s[i]=='E'))number_range("native JSON accepts exact integers only");
            int64_t v=0;auto r=std::from_chars(s.data()+start,s.data()+i,v);
            if(r.ec!=std::errc{}||r.ptr!=s.data()+i)number_range("integer outside i64");
            return v;
        }
        syntax("unexpected JSON token");
    }
};
void quote(std::string& s,std::string_view v,bool short_control){
    static constexpr char hex[]="0123456789abcdef";s.push_back('"');
    for(unsigned char c:v){switch(c){case '"':s+="\\\"";break;case '\\':s+="\\\\";break;case '\b':s+=short_control?"\\b":"\\u0008";break;case '\f':s+=short_control?"\\f":"\\u000c";break;case '\n':s+="\\n";break;case '\r':s+="\\r";break;case '\t':s+="\\t";break;default:if(c<32){s+="\\u00";s.push_back(hex[c>>4]);s.push_back(hex[c&15]);}else s.push_back(char(c));}}
    s.push_back('"');
}
void write_json(std::string& s,const Json& j,bool short_control) {
    if(j.is_null())s+="null";
    else if(j.is_bool())s+=j.as_bool()?"true":"false";
    else if(j.is_int())s+=std::to_string(j.as_int());
    else if(j.is_text())quote(s,j.as_text(),short_control);
    else if(j.is_array()){s+='[';bool first=true;for(auto& v:j.as_array()){if(!first)s+=',';first=false;write_json(s,v,short_control);}s+=']';}
    else{s+='{';bool first=true;for(auto&[k,v]:j.as_object()){if(!first)s+=',';first=false;quote(s,k,short_control);s+=':';write_json(s,v,short_control);}s+='}';}
}
} // namespace
Json parse(std::string_view s){
    need(s.size()<=MAX_BYTES,"E_RESOURCE","JSON byte limit");Parser p{s};Json out=p.val();p.ws();p.req(p.i==s.size(),"trailing JSON data");Size z;measure(out,z,"$");return out;
}
std::string dump(const Json& j){std::string out;write_json(out,j,false);return out;}
std::string identity_dump(const Json& j,IdentityProfile profile){
    std::string out;write_json(out,j,profile==IdentityProfile::PublicV1);return out;
}
} // namespace bind
