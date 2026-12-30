// No filesystem, network, package aliases or host authorization. This is a
// deterministic stable-reference linker over supplied immutable package data.
#include "frontend_detail.hpp"
#include <algorithm>
#include <deque>
#include <set>

namespace bind {
namespace {
using Coord=std::pair<std::string,std::string>;
using A=Json::Array;
using O=Json::Object;
using S=std::set<std::string,std::less<>>;
using Views=std::map<std::string,const Json*,std::less<>>;

bool identity(const Json& j){return j.is_text()&&!j.as_text().empty()&&j.as_text().size()<=1024;}
bool coordinate(const Json& j){
    if(!identity(j)||j.as_text().size()>128)return false;
    for(unsigned char c:j.as_text())if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return false;
    return true;
}
void shape(const Json& j,std::initializer_list<std::string_view> required,
           std::initializer_list<std::string_view> optional,const std::string& p){
    need(j.is_object(),"E_SCHEMA","expected object",p);
    for(auto k:required)need(j.contains(k),"E_SCHEMA","missing field: "+std::string(k),p);
    for(auto&[k,_]:j.as_object())need(std::find(required.begin(),required.end(),k)!=required.end()||
        std::find(optional.begin(),optional.end(),k)!=optional.end(),"E_SCHEMA","unexpected field: "+k,p);
}
bool exact_version(const Json& j){return coordinate(j)&&j.as_text()!="latest"&&j.as_text()!="head"&&j.as_text()!="stable";}
// Diagnostic text is bounded independently of the stable ID/value data.
// Never repeatedly copy a megabyte-sized user record key into every child.
std::string subpath(std::string_view base,std::string_view suffix,std::string_view key={}){
    constexpr size_t cap=1008;
    std::string out;out.reserve(std::min<size_t>(1024,base.size()+suffix.size()+std::min(key.size(),size_t(1024))));
    bool cut=false;
    for(auto x:{base,suffix,key}){
        size_t n=std::min(x.size(),cap-out.size());
        if(n<x.size()){while(n&&(static_cast<unsigned char>(x[n])&0xc0)==0x80)--n;cut=true;}
        out.append(x.substr(0,n));
        if(cut)break;
    }
    if(cut)out+="...[truncated]";
    return out;
}
std::string qualified(const Coord& c,std::string_view def){
    // Package/version syntax excludes @ and :, so concatenation is injective
    // even when the stable local DefID itself contains delimiters.
    return c.first+"@"+c.second+"::"+std::string(def);
}
struct Refer {Coord coord;std::string def;bool operator<(const Refer& o)const{
    if(coord!=o.coord)return coord<o.coord;
    return def<o.def;
}};
struct Package {
    Views defs,imports;
    S exports;
};
struct Linker {
    std::map<Coord,Package> packages;
    std::set<Refer> reached;
    std::deque<Refer> pending;
    O defs,imports;
    Size linked_size;
    size_t extra_bytes=0;
    explicit Linker(const Json& bundle){header(bundle);}
    void partition(Package& p,const Json& block,const std::string& path) {
        if(block.contains("defs")){
            const auto& ds=block.at("defs");need(ds.is_object(),"E_SCHEMA","expected defs map",path);
            for(auto&[k,v]:ds.as_object()){
                need(!k.empty()&&k.size()<=1024&&!p.imports.contains(k)&&p.defs.emplace(k,&v).second,
                    "E_LINK","duplicate/invalid stable definition ID in package",path);
            }
        }
        if(block.contains("imports")){
            const auto& is=block.at("imports");need(is.is_object(),"E_SCHEMA","expected imports map",path);
            for(auto&[k,v]:is.as_object()){
                need(!k.empty()&&k.size()<=1024&&!p.defs.contains(k)&&p.imports.emplace(k,&v).second,
                    "E_LINK","duplicate/invalid stable import ID in package",path);
            }
        }
    }
    void header(const Json& bundle){
        shape(bundle,{"schema","entry","packages"},{},"$");
        need(bundle.at("schema")==Json("bind-bundle-v1"),"E_SCHEMA","unknown bundle schema","$/schema");
        size_t i=0;
        const auto& ps=bundle.at("packages");need(ps.is_array(),"E_SCHEMA","expected packages array","$/packages");
        for(auto& b:ps.as_array()){
            auto q="$/packages/"+std::to_string(i++);
            shape(b,{"id","version","exports"},{"defs","imports","modules"},q);
            need(coordinate(b.at("id"))&&exact_version(b.at("version")),"E_LINK","invalid exact package coordinate",q);
            need(b.contains("defs")||b.contains("modules"),"E_LINK","package requires definitions or module partitions",q);
            Coord c{b.at("id").as_text(),b.at("version").as_text()};
            auto [at,inserted]=packages.emplace(c,Package{});
            need(inserted,"E_LINK","duplicate exact package coordinate",q);
            auto& p=at->second;partition(p,b,q);
            if(b.contains("modules")){
                const auto& ms=b.at("modules");need(ms.is_object(),"E_SCHEMA","expected modules map",q);
                for(auto&[module,body]:ms.as_object()){
                    need(!module.empty()&&module.size()<=1024,"E_LINK","invalid module ID",q);
                    auto mp=subpath(q,"/modules/",module);
                    shape(body,{},{"defs","imports"},mp);
                    need(body.contains("defs")||body.contains("imports"),"E_LINK","empty module partition",mp);
                    partition(p,body,mp);
                }
            }
            const auto& ex=b.at("exports");need(ex.is_array(),"E_SCHEMA","expected exports array",q);
            for(auto& x:ex.as_array()){
                need(identity(x)&&p.defs.contains(x.as_text())&&p.exports.insert(x.as_text()).second,
                    "E_LINK","unknown, duplicated, or foreign export",q);
            }
        }
    }
    Refer pinned(const Json& j,const std::string& path){
        shape(j,{"package","version","def"},{},path);
        need(coordinate(j.at("package"))&&exact_version(j.at("version"))&&identity(j.at("def")),
             "E_LINK","invalid pinned definition reference",path);
        return {{j.at("package").as_text(),j.at("version").as_text()},j.at("def").as_text()};
    }
    const Package& package(const Coord& c,const std::string& path){
        auto p=packages.find(c);need(p!=packages.end(),"E_LINK","missing exact package "+c.first+"@"+c.second,path);
        return p->second;
    }
    void enqueue(const Refer& r){if(reached.insert(r).second)pending.push_back(r);}
    std::string resolve(const Coord& caller,const Json& j,const std::string& path,bool allow_import){
        Refer r;
        if(identity(j))r={caller,j.as_text()};
        else r=pinned(j,path);
        auto& p=package(r.coord,path);
        if(r.coord!=caller){
            need(p.exports.contains(r.def),"E_LINK","cross-package target is not exported: "+qualified(r.coord,r.def),path);
            need(p.defs.contains(r.def),"E_LINK","cross-package target must be a checked definition",path);
        }else{
            need(p.defs.contains(r.def)||(allow_import&&p.imports.contains(r.def)),"E_LINK","missing local stable target: "+qualified(r.coord,r.def),path);
        }
        enqueue(r);
        // Each rewritten edge adds bounded coordinate metadata. The original
        // input already passed the graph transport budget.
        size_t add=r.coord.first.size()+r.coord.second.size()+3;
        need(add<=MAX_BYTES-extra_bytes,"E_RESOURCE","linked reference expansion limit",path);extra_bytes+=add;
        return qualified(r.coord,r.def);
    }
    // Traverse known semantic positions only. Constants are opaque data even
    // if their JSON shape contains "op", "target" or package-looking text.
    void type(Json& t,const Coord& c,const std::string& p){
        if(!t.is_object())return;
        if(t.contains("list"))type(t.at("list"),c,p+"/list");
        if(t.contains("map"))type(t.at("map"),c,p+"/map");
        if(t.contains("cell"))type(t.at("cell"),c,p+"/cell");
        if(t.contains("record")&&t.at("record").is_object())
            for(auto&[k,v]:t.at("record").as_object())type(v,c,subpath(p,"/record/",k));
        if(t.contains("sum")&&t.at("sum").is_object())
            for(auto&[k,v]:t.at("sum").as_object())type(v,c,subpath(p,"/sum/",k));
        if(t.contains("closure")&&t.at("closure").is_object()){
            auto& s=t.at("closure");
            if(s.contains("target"))s.at("target")=resolve(c,s.at("target"),p+"/closure/target",false);
            if(s.contains("params")&&s.at("params").is_object())
                for(auto&[k,v]:s.at("params").as_object())type(v,c,subpath(p,"/closure/params/",k));
            if(s.contains("returns"))type(s.at("returns"),c,p+"/closure/returns");
        }
    }
    void edges(Json& j,const Coord& c,const std::string& p){
        if(!j.is_array())return;
        size_t i=0;for(auto& e:j.as_array()){
            if(e.is_object()&&e.contains("value"))expression(e.at("value"),c,p+"/"+std::to_string(i)+"/value");
            ++i;
        }
    }
    void expression(Json& x,const Coord& c,const std::string& p){
        if(!x.is_object()||!x.contains("op")||!x.at("op").is_text())return;
        auto op=x.at("op").as_text();
        if(op=="const"||op=="ref"||op=="const_float")return;
        if(op=="call"||op=="closure"){
            if(x.contains("target"))x.at("target")=resolve(c,x.at("target"),p+"/target",op=="call");
            auto key=op=="call"?"args":"captures";
            if(x.contains(key))edges(x.at(key),c,p+"/"+key);
        }else if(op=="invoke"){
            if(x.contains("value"))expression(x.at("value"),c,p+"/value");
            if(x.contains("args"))edges(x.at("args"),c,p+"/args");
        }else if(op=="attempt"){
            if(x.contains("value"))expression(x.at("value"),c,p+"/value");
        }else if(op=="variant"){
            if(x.contains("type"))type(x.at("type"),c,p+"/type");
            if(x.contains("value"))expression(x.at("value"),c,p+"/value");
        }else if(op=="record"){
            if(x.contains("type"))type(x.at("type"),c,p+"/type");
            if(x.contains("fields")&&x.at("fields").is_object())
                for(auto&[k,v]:x.at("fields").as_object())expression(v,c,subpath(p,"/fields/",k));
        }else if(op=="cast_int"||op=="cast_numeric"){
            if(x.contains("value"))expression(x.at("value"),c,p+"/value");
        }else if(op=="list"||op=="prim"||op=="int_binary"||op=="bit_binary"||op=="bit_unary"||op=="shift"||op=="int_compare"||op=="float_binary"||op=="float_unary"||op=="float_compare"){
            auto k=op=="list"?"items":"args";
            if(x.contains(k)&&x.at(k).is_array()){
                size_t i=0;for(auto& v:x.at(k).as_array())expression(v,c,p+"/"+k+"/"+std::to_string(i++));
            }
        }
    }
    void block(Json& b,const Coord& c,const std::string& p){
        if(!b.is_array())return;
        size_t i=0;for(auto& x:b.as_array()){
            auto q=p+"/"+std::to_string(i++);
            if(!x.is_object()||!x.contains("op")||!x.at("op").is_text())continue;
            auto op=x.at("op").as_text();
            if(op=="bind"||op=="end"||op=="emit"){
                if(x.contains("value")&&!x.at("value").is_null())expression(x.at("value"),c,q+"/value");
                if(op=="emit"&&x.contains("target"))expression(x.at("target"),c,q+"/target");
            }else if(op=="activate"||op=="atomic"){
                if(x.contains("cond"))expression(x.at("cond"),c,q+"/cond");
                if(x.contains("body"))block(x.at("body"),c,q+"/body");
                if(x.contains("else"))block(x.at("else"),c,q+"/else");
            }else if(op=="match"){
                if(x.contains("value"))expression(x.at("value"),c,q+"/value");
                if(x.contains("cases")&&x.at("cases").is_object())
                    for(auto& [case_id,arm]:x.at("cases").as_object()){
                        if(arm.is_object()&&arm.contains("body"))block(arm.at("body"),c,subpath(q,"/cases/",case_id)+"/body");
                    }
            }else if(op=="wait"){
                if(x.contains("timeout"))expression(x.at("timeout"),c,q+"/timeout");
            }else if(op=="spawn"||op=="join"){
                if(x.contains("group"))expression(x.at("group"),c,q+"/group");
                if(op=="spawn"){
                    if(x.contains("target"))x.at("target")=resolve(c,x.at("target"),q+"/target",false);
                    if(x.contains("args"))edges(x.at("args"),c,q+"/args");
                }
            }
        }
    }
    Json run(const Json& bundle){
        Refer root=pinned(bundle.at("entry"),"$/entry");auto& rp=package(root.coord,"$/entry");
        need(rp.defs.contains(root.def),"E_LINK","application root must be a local checked definition","$/entry");
        enqueue(root);
        while(!pending.empty()){
            Refer r=std::move(pending.front());pending.pop_front();
            auto& p=package(r.coord,"$/packages");auto name=qualified(r.coord,r.def);
            auto path=subpath("$","/linked/",name);
            // A declaration is copied once into the linked graph. For old
            // programs callers/callees still share exactly one definition.
            if(auto i=p.defs.find(r.def);i!=p.defs.end()){
                Json body=*i->second;
                if(body.is_object()){
                    if(body.contains("params")&&body.at("params").is_object())
                        for(auto&[k,v]:body.at("params").as_object())type(v,r.coord,subpath(path,"/params/",k));
                    if(body.contains("returns"))type(body.at("returns"),r.coord,path+"/returns");
                    if(body.contains("exits")&&body.at("exits").is_object())
                        for(auto& [k,v]:body.at("exits").as_object())type(v,r.coord,subpath(path,"/exits/",k));
                    if(body.contains("body"))block(body.at("body"),r.coord,path+"/body");
                }
                bump(linked_size,1,8+name.size(),path);measure(body,linked_size,path);
                defs.emplace(std::move(name),std::move(body));
            }else{
                auto foreign=p.imports.find(r.def);need(foreign!=p.imports.end(),"E_LINK","missing reached import",path);
                bump(linked_size,1,8+name.size(),path);measure(*foreign->second,linked_size,path);
                imports.emplace(std::move(name),*foreign->second);
            }
        }
        O graph{{"schema",1},{"entry",qualified(root.coord,root.def)},{"defs",std::move(defs)}};
        if(!imports.empty())graph.emplace("imports",std::move(imports));
        Json linked(std::move(graph));
        // The linker is not an alternative checker. Its result must pass the
        // very same admission gate as direct JSON graphs.
        (void)lower(linked);
        return linked;
    }
};
} // namespace
Json link_bundle(const Json& bundle){
    Size before;measure(bundle,before,"$");return Linker(bundle).run(bundle);
}
} // namespace bind
