#include "sqlite_local.hpp"
#include <dlfcn.h>
#include <climits>
#include <cstring>
#include <limits>

namespace bind::durable::sql {
namespace {
// Exact public SQLite C ABI declarations for the small operation subset. The
// runtime library already exists on this machine; no invented struct layouts.
struct sqlite3;
struct sqlite3_stmt;
using sqlite3_int64=long long;
static_assert(sizeof(sqlite3_int64)==8);
using Destructor=void(*)(void*);
using ExecCallback=int(*)(void*,int,char**,char**);
constexpr int OK=0,ROW=100,DONE=101,INTEGER=1,TEXT=3,NULLTYPE=5;
constexpr int OPEN_READWRITE=2,OPEN_CREATE=4,OPEN_FULLMUTEX=0x10000;
struct Api {
    void* module=nullptr;
    int (*open_v2)(const char*,sqlite3**,int,const char*);
    int (*close_v2)(sqlite3*);
    const char* (*errmsg)(sqlite3*);
    int (*busy_timeout)(sqlite3*,int);
    int (*exec)(sqlite3*,const char*,ExecCallback,void*,char**);
    void (*free)(void*);
    int (*prepare_v2)(sqlite3*,const char*,int,sqlite3_stmt**,const char**);
    int (*finalize)(sqlite3_stmt*);
    int (*step)(sqlite3_stmt*);
    int (*bind_parameter_count)(sqlite3_stmt*);
    int (*bind_null)(sqlite3_stmt*,int);
    int (*bind_int64)(sqlite3_stmt*,int,sqlite3_int64);
    int (*bind_text)(sqlite3_stmt*,int,const char*,int,Destructor);
    int (*column_count)(sqlite3_stmt*);
    const char* (*column_name)(sqlite3_stmt*,int);
    int (*column_type)(sqlite3_stmt*,int);
    sqlite3_int64 (*column_int64)(sqlite3_stmt*,int);
    const unsigned char* (*column_text)(sqlite3_stmt*,int);
    int (*column_bytes)(sqlite3_stmt*,int);
    sqlite3_int64 (*last_insert_rowid)(sqlite3*);
    int (*changes)(sqlite3*);
    int (*libversion_number)();
    template<class F> F sym(const char* name){
        auto p=dlsym(module,name);
        if(!p)throw Error("E_SQLITE",std::string("missing SQLite ABI symbol ")+name);
        static_assert(sizeof(F)==sizeof(p));F f;std::memcpy(&f,&p,sizeof(f));return f;
    }
    Api(){
        module=dlopen("libsqlite3.so.0",RTLD_NOW|RTLD_LOCAL);
        if(!module)throw Error("E_SQLITE","local SQLite library unavailable");
        try{
#define LOAD(n) n=sym<decltype(n)>("sqlite3_" #n)
            LOAD(open_v2);LOAD(close_v2);LOAD(errmsg);LOAD(busy_timeout);LOAD(exec);LOAD(free);
            LOAD(prepare_v2);LOAD(finalize);LOAD(step);LOAD(bind_parameter_count);LOAD(bind_null);LOAD(bind_int64);LOAD(bind_text);
            LOAD(column_count);LOAD(column_name);LOAD(column_type);LOAD(column_int64);LOAD(column_text);LOAD(column_bytes);
            LOAD(last_insert_rowid);LOAD(changes);LOAD(libversion_number);
#undef LOAD
            if(libversion_number()<3024000)throw Error("E_SQLITE","SQLite >=3.24 required for upsert");
        }catch(...){dlclose(module);throw;}
    }
    ~Api(){if(module)dlclose(module);}
};
Api& api(){static Api a;return a;}
void need(bool b,std::string what){if(!b)throw Error("E_SQLITE",std::move(what));}
struct Statement {
    sqlite3* db;sqlite3_stmt* p=nullptr;
    void check(int rc){if(rc!=OK)throw Error("E_SQLITE",api().errmsg(db));}
    Statement(sqlite3* d,std::string_view query,const Json::Array& args):db(d){
        need(query.size()<=INT_MAX&&args.size()<=INT_MAX,"SQL statement too large");
        const char* tail=nullptr;
        int rc=api().prepare_v2(db,query.data(),int(query.size()),&p,&tail);
        try{
            check(rc);need(p!=nullptr,"empty SQL statement");
            // All prepared SQL is a single internal constant statement.
            for(auto ptr=tail;ptr&&ptr<query.data()+query.size();++ptr)need(*ptr==' '||*ptr=='\r'||*ptr=='\n'||*ptr=='\t'||*ptr==';',"multiple SQL statements forbidden");
            need(api().bind_parameter_count(p)==int(args.size()),"SQL parameter count mismatch");
            int index=0;
            for(auto& value:args){
                ++index;
                if(value.is_null())check(api().bind_null(p,index));
                else if(value.is_int())check(api().bind_int64(p,index,value.as_int()));
                else if(value.is_bool())check(api().bind_int64(p,index,value.as_bool()?1:0));
                else if(value.is_text()){
                    auto& text=value.as_text();need(text.size()<=INT_MAX,"SQL text too large");
                    check(api().bind_text(p,index,text.data(),int(text.size()),reinterpret_cast<Destructor>(-1)));
                }else throw Error("E_SQLITE","SQL transport must be integer/text/null");
            }
        }catch(...){if(p)api().finalize(p);p=nullptr;throw;}
    }
    ~Statement(){if(p)api().finalize(p);}
    Json row(){
        Json::Object out;
        for(int i=0;i<api().column_count(p);++i){
            std::string name=api().column_name(p,i);Json value;
            switch(api().column_type(p,i)){
            case NULLTYPE:break;
            case INTEGER:value=Json(int64_t(api().column_int64(p,i)));break;
            case TEXT:{auto x=api().column_text(p,i);int n=api().column_bytes(p,i);
                need(x||n==0,"SQLite text conversion failed");value=Json(std::string(reinterpret_cast<const char*>(x?x:reinterpret_cast<const unsigned char*>("")),size_t(n)));break;}
            default:throw Error("E_SQLITE","unsupported column type");
            }
            need(out.emplace(std::move(name),std::move(value)).second,"ambiguous SQL column");
        }return out;
    }
};
}
struct Db::Impl {sqlite3* handle=nullptr;~Impl(){if(handle)api().close_v2(handle);}};
Db::Db(std::string_view path):impl_(std::make_unique<Impl>()){
    need(!path.empty()&&path.find('\0')==std::string_view::npos,"invalid database path");
    std::string p(path);
    int rc=api().open_v2(p.c_str(),&impl_->handle,OPEN_READWRITE|OPEN_CREATE|OPEN_FULLMUTEX,nullptr);
    if(rc!=OK)throw Error("E_SQLITE",impl_->handle?api().errmsg(impl_->handle):"database open failed");
    if(api().busy_timeout(impl_->handle,30000)!=OK)throw Error("E_SQLITE","SQLite busy timeout failed");
    script("PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;");
    need(scalar("PRAGMA journal_mode")==Json(path==":memory:"?"memory":"wal"),"requested durable WAL mode unavailable");
    need(scalar("PRAGMA synchronous")==Json(2)&&scalar("PRAGMA foreign_keys")==Json(1),"SQLite durable settings unavailable");
}
Db::~Db()=default;
void Db::script(std::string_view sql){
    std::string s(sql);char* message=nullptr;int rc=api().exec(impl_->handle,s.c_str(),nullptr,nullptr,&message);
    std::string error=message?message:api().errmsg(impl_->handle);if(message)api().free(message);if(rc!=OK)throw Error("E_SQLITE",error);
}
void Db::exec(std::string_view sql,const Json::Array& args){
    Statement q(impl_->handle,sql,args);int rc=api().step(q.p);
    if(rc!=DONE)throw Error("E_SQLITE",rc==ROW?"unexpected SQL result":api().errmsg(impl_->handle));
}
Json::Array Db::rows(std::string_view sql,const Json::Array& args){
    Statement q(impl_->handle,sql,args);Json::Array rows;
    for(;;){int rc=api().step(q.p);if(rc==DONE)return rows;if(rc!=ROW)throw Error("E_SQLITE",api().errmsg(impl_->handle));rows.push_back(q.row());}
}
std::optional<Json> Db::one(std::string_view sql,const Json::Array& args){
    Statement q(impl_->handle,sql,args);int rc=api().step(q.p);if(rc==DONE)return {};
    if(rc!=ROW)throw Error("E_SQLITE",api().errmsg(impl_->handle));
    auto row=q.row();rc=api().step(q.p);
    if(rc!=DONE)throw Error("E_SQLITE","expected at most one SQL row");
    return row;
}
Json Db::scalar(std::string_view sql,const Json::Array& args){
    auto row=one(sql,args);if(!row)return {};need(row->as_object().size()==1,"expected scalar SQL column");return row->as_object().begin()->second;
}
int64_t Db::changes() const{return api().changes(impl_->handle);}
int64_t Db::last_rowid() const{return api().last_insert_rowid(impl_->handle);}
}
