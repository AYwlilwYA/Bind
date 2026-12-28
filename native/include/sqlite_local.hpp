#pragma once
#include "ir.hpp"
#include <memory>
#include <optional>
#include <string>
#include <string_view>

namespace bind::durable::sql {
// Deliberately narrow local SQLite boundary. No hidden SQL interpreter and no
// external services. All user values are bound, not interpolated as SQL.
class Db {
    struct Impl;
    std::unique_ptr<Impl> impl_;
public:
    explicit Db(std::string_view path);
    ~Db();
    Db(const Db&)=delete;
    Db& operator=(const Db&)=delete;
    void script(std::string_view sql);
    void exec(std::string_view sql,const Json::Array& args={});
    Json::Array rows(std::string_view sql,const Json::Array& args={});
    std::optional<Json> one(std::string_view sql,const Json::Array& args={});
    Json scalar(std::string_view sql,const Json::Array& args={});
    int64_t last_rowid() const;
    int64_t changes() const;
};
class Tx {
    Db& db_;
    bool active_=true;
public:
    explicit Tx(Db& d):db_(d){db_.exec("BEGIN IMMEDIATE");}
    Tx(const Tx&)=delete;
    ~Tx() noexcept{if(active_)try{db_.exec("ROLLBACK");}catch(...){}}
    void commit(){db_.exec("COMMIT");active_=false;}
};
}
