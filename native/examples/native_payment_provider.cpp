#include "native_payment_provider.hpp"
#include "sqlite_local.hpp"
#include "digest.hpp"
#include <algorithm>
#include <chrono>
#include <cerrno>
#include <csignal>
#include <map>
#include <set>
#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <thread>
#include <climits>

extern char** environ;
namespace bind::sample {
namespace {
using J=Json;using A=J::Array;using O=J::Object;using durable::sql::Db;using durable::sql::Tx;
[[noreturn]] void fail(std::string m){throw Error("E_PROVIDER",std::move(m));}
void need(bool ok,std::string m){if(!ok)fail(std::move(m));}
const J nil;
const J& get(const J& j,std::string_view k,const J& fallback=nil){need(j.is_object(),"expected provider record");return j.contains(k)?j.at(k):fallback;}
std::string text(const J& j){need(j.is_text()&&!j.as_text().empty(),"invalid provider identity");return j.as_text();}
int64_t num(const J& j){need(j.is_int(),"expected provider integer");return j.as_int();}
int64_t time(const J& j){auto n=num(j);need(n>=0,"invalid provider time");return n;}
int64_t add(int64_t a,int64_t b){need(a>=0&&b>=0&&b<=INT64_MAX-a,"provider time overflow");return a+b;}
J enc(const J& j){return dump(j);}
J dec(const J& j){return j.is_null()?J():parse(j.as_text());}
bool includes(const J& j,int64_t i){return std::find(j.as_array().begin(),j.as_array().end(),J(i))!=j.as_array().end();}
A decode_rows(A rows,std::string_view field){for(auto& r:rows)r.at(field)=dec(r.at(field));return rows;}
struct Child {
    pid_t pid=-1;int input=-1;std::optional<int> reaped;
    Child(){
        int fds[2];need(pipe2(fds,O_CLOEXEC)==0,"could not allocate isolated child pipe");
        for(auto& fd:fds)if(fd<3){int replacement=fcntl(fd,F_DUPFD_CLOEXEC,3);if(replacement<0){close(fds[0]);close(fds[1]);fail("cannot isolate child pipe descriptors");}close(fd);fd=replacement;}
        posix_spawn_file_actions_t actions;int rc=posix_spawn_file_actions_init(&actions);
        if(rc){close(fds[0]);close(fds[1]);fail("cannot initialize spawn actions");}
        auto action=[&](int result){if(rc==0)rc=result;};
        action(posix_spawn_file_actions_adddup2(&actions,fds[0],STDIN_FILENO));
        action(posix_spawn_file_actions_addopen(&actions,STDOUT_FILENO,"/dev/null",O_WRONLY,0));
        action(posix_spawn_file_actions_addopen(&actions,STDERR_FILENO,"/dev/null",O_WRONLY,0));
        action(posix_spawn_file_actions_addclose(&actions,fds[0]));
        action(posix_spawn_file_actions_addclose(&actions,fds[1]));
        char cmd[]="/bin/cat";char* argv[]={cmd,nullptr};
        if(rc==0)rc=posix_spawn(&pid,cmd,&actions,nullptr,argv,environ);
        posix_spawn_file_actions_destroy(&actions);close(fds[0]);
        if(rc){close(fds[1]);pid=-1;fail("isolated child spawn failed");}
        input=fds[1];
    }
    ~Child() noexcept{
        if(input>=0){close(input);input=-1;}
        // Only a child actually owned by this instance may be signalled; a
        // persisted PID from another process is never treated as authority.
        try{if(!poll()){kill(pid,SIGTERM);if(!wait_for(std::chrono::seconds(2))){kill(pid,SIGKILL);(void)wait_for(std::chrono::seconds(2));}}}catch(...){}
    }
    std::optional<int> poll(){
        if(reaped)return reaped;
        int status=0;pid_t r;do{r=waitpid(pid,&status,WNOHANG);}while(r<0&&errno==EINTR);
        need(r>=0,"lost owned child wait handle");
        if(r==0)return {};
        need(r==pid,"unexpected child wait identity");
        if(WIFEXITED(status))reaped=WEXITSTATUS(status);else if(WIFSIGNALED(status))reaped=-WTERMSIG(status);else fail("unknown child exit status");
        return reaped;
    }
    std::optional<int> wait_for(std::chrono::milliseconds limit){
        auto end=std::chrono::steady_clock::now()+limit;
        do{if(auto x=poll())return x;std::this_thread::sleep_for(std::chrono::milliseconds(1));}while(std::chrono::steady_clock::now()<end);
        return poll();
    }
    std::optional<int> terminate(){
        if(!poll())need(kill(pid,SIGTERM)==0||errno==ESRCH,"cannot request isolated child stop");
        auto code=wait_for(std::chrono::seconds(2));if(code&&input>=0){close(input);input=-1;}return code;
    }
};
constexpr const char* schema=R"SQL(
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS plans(key TEXT PRIMARY KEY,entries TEXT NOT NULL,override TEXT NOT NULL,stuck TEXT NOT NULL,isolated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY,key TEXT NOT NULL,payload TEXT NOT NULL,endpoint TEXT NOT NULL,first_time INTEGER NOT NULL,ordinal INTEGER NOT NULL,outcome TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS effects(seq INTEGER PRIMARY KEY AUTOINCREMENT,key TEXT NOT NULL,payload TEXT NOT NULL,amount INTEGER NOT NULL,request TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS deliveries(id TEXT PRIMARY KEY,receipt TEXT NOT NULL,due INTEGER NOT NULL,acked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY,payload TEXT NOT NULL,receipt_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS leases(request TEXT PRIMARY KEY,stuck INTEGER NOT NULL,isolated INTEGER NOT NULL,status TEXT NOT NULL,pid INTEGER,stop_requested INTEGER,terminate_requested INTEGER,ack_due INTEGER,exit_code INTEGER,ack_time INTEGER);
)SQL";
}
struct PaymentProvider::Impl {
    mutable Db db;bool dedup;
    std::map<std::string,std::unique_ptr<Child>,std::less<>> children;
    Impl(std::string path,bool d):db(path),dedup(d){db.script(schema);Tx t(db);
        db.exec("INSERT OR IGNORE INTO settings VALUES(?,?)",A{"dedup",dedup?"True":"False"});
        db.exec("INSERT OR IGNORE INTO settings VALUES(?,?)",A{"opening","1000000"});
        need(db.scalar("SELECT value FROM settings WHERE key='dedup'")==J(dedup?"True":"False"),"provider dedup configuration cannot change on restart");t.commit();
    }
    int64_t balance()const{return std::stoll(text(db.scalar("SELECT value FROM settings WHERE key='opening'")))-num(db.scalar("SELECT COALESCE(SUM(amount),0) FROM effects"));}
    std::optional<J> lease(std::string_view id){return db.one("SELECT * FROM leases WHERE request=?",A{std::string(id)});}
    J response(const std::optional<J>& r){
        if(!r)return O{{"status","absent"},{"proof","no lease for exact request identity"}};
        auto status=text(r->at("status"));bool isolated=num(r->at("isolated"))!=0;
        if(status=="stopped")return O{{"status","stopped"},{"isolated",isolated},{"exit_code",r->at("exit_code")},{"ack_time",r->at("ack_time")},{"pid",r->at("pid")},{"proof",isolated?"observed child exit":"cooperative simulated handle ack"}};
        if(status=="terminating")return O{{"status","terminating"},{"ack_due",r->at("ack_due")},{"terminate_requested",r->at("terminate_requested")},{"exit_code",r->at("exit_code")},{"pid",r->at("pid")}};
        if(status=="quarantined")return O{{"status","quarantined"},{"proof","no confirmed stop; unsafe to force terminate"}};
        return O{{"status","pending"},{"isolated",isolated}};
    }
};
PaymentProvider::PaymentProvider(std::string path,bool dedup):p_(std::make_unique<Impl>(std::move(path),dedup)){}
PaymentProvider::~PaymentProvider()=default;
void PaymentProvider::plan(std::string key,const A& entries,J override_receipt,A stuck,A isolated){
    need(!key.empty()&&!entries.empty()&&override_receipt.is_object(),"invalid provider plan");
    static const std::set<std::string,std::less<>> allowed={"paid","declined","failed","network","pending409"};
    for(auto& e:entries){need(e.is_array()&&e.as_array().size()==2,"invalid service plan entry");if(!e.as_array()[0].is_null())time(e.as_array()[0]);need(allowed.contains(text(e.as_array()[1])),"unknown provider result");}
    for(auto& i:stuck)need(i.is_int()&&i.as_int()>=0&&uint64_t(i.as_int())<entries.size(),"invalid stuck index");
    for(auto& i:isolated)need(i.is_int()&&std::find(stuck.begin(),stuck.end(),i)!=stuck.end(),"isolated lease must be stuck");
    Tx t(p_->db);p_->db.exec("INSERT INTO plans VALUES(?,?,?,?,?)",A{key,enc(entries),enc(override_receipt),enc(stuck),enc(isolated)});t.commit();
}
void PaymentProvider::submit(const J& intent){
    auto id=text(intent.at("id")),key=text(intent.at("operation_key")),endpoint=text(intent.at("endpoint"));auto payload=intent.at("payload");auto t=time(intent.at("time"));
    need(endpoint=="simulated_charge"&&payload.is_object()&&payload.as_object().size()==2&&payload.contains("amount")&&payload.contains("currency")&&payload.at("amount").is_int()&&payload.at("amount").as_int()>0&&payload.at("currency").is_text(),"unsupported simulated provider request");
    auto& db=p_->db;Tx tx(db);auto previous=db.one("SELECT * FROM requests WHERE id=?",A{id});
    if(previous){need(previous->at("key")==J(key)&&previous->at("payload")==enc(payload)&&previous->at("endpoint")==J(endpoint),"transport identity payload mismatch");tx.commit();return;}
    auto plan=db.one("SELECT entries,override,stuck,isolated FROM plans WHERE key=?",A{key});need(bool(plan),"missing independent provider scenario");
    auto ordinal=num(db.scalar("SELECT COUNT(*) FROM requests WHERE key=?",A{key}));auto entries=dec(plan->at("entries")).as_array();
    J delay;std::string outcome="network";if(uint64_t(ordinal)<entries.size()){delay=entries[size_t(ordinal)].as_array()[0];outcome=text(entries[size_t(ordinal)].as_array()[1]);}
    J result=O{{"source","charge"},{"detail",outcome}},receipt_id;
    if(outcome=="paid"){
        auto cached=p_->dedup?db.one("SELECT payload,receipt_id FROM cache WHERE key=?",A{key}):std::optional<J>{};
        if(cached&&cached->at("payload")!=enc(payload)){outcome="failed";result=O{{"source","charge"},{"detail","operation key payload mismatch"}};}
        else{
            if(!cached){need(p_->balance()>=num(payload.at("amount")),"simulated balance exhausted");
                db.exec("INSERT INTO effects(key,payload,amount,request) VALUES(?,?,?,?)",A{key,enc(payload),payload.at("amount"),id});receipt_id=J(std::to_string(db.last_rowid()));
                if(p_->dedup)db.exec("INSERT INTO cache VALUES(?,?,?)",A{key,enc(payload),receipt_id});
            }else receipt_id=cached->at("receipt_id");
            result=O{{"receipt",int64_t(std::stoll(text(receipt_id)))},{"key",key},{"params",payload}};
            auto override=dec(plan->at("override"));for(auto& [k,v]:override.as_object())result.as_object()[k]=v;
        }
    }
    db.exec("INSERT INTO requests VALUES(?,?,?,?,?,?,?)",A{id,key,enc(payload),endpoint,t,ordinal,outcome});
    std::unique_ptr<Child> child;
    if(intent.contains("lease")){
        bool stuck=includes(dec(plan->at("stuck")),ordinal),isolated=includes(dec(plan->at("isolated")),ordinal);
        J pid;if(isolated){child=std::make_unique<Child>();pid=J(int64_t(child->pid));}
        db.exec("INSERT INTO leases(request,stuck,isolated,status,pid) VALUES(?,?,?,?,?)",A{id,int64_t(stuck),int64_t(isolated),"active",pid});
    }
    if(!delay.is_null()){
        auto due=add(t,time(delay));auto delivery="delivery:"+sha256_bytes(dump(A{id,delay,outcome}));
        bool known=bool(db.one("SELECT 1 FROM effects WHERE key=? LIMIT 1",A{key}));
        bool terminal=outcome=="paid"||(outcome=="declined"&&!known);
        J envelope=O{{"delivery_id",delivery},{"intent_id",id},{"endpoint",endpoint},{"operation_key",get(result,"key",J(key))},
            {"payload",get(result,"params",payload)},{"receipt_id",receipt_id},{"outcome",outcome},{"terminal",terminal},{"success",outcome=="paid"},{"result",result},{"due",due}};
        db.exec("INSERT INTO deliveries VALUES(?,?,?,0)",A{delivery,enc(envelope),due});
    }
    tx.commit();if(child)p_->children.emplace(id,std::move(child));
}
std::optional<int64_t> PaymentProvider::next_due(){auto x=p_->db.scalar("SELECT MIN(due) FROM deliveries WHERE acked=0");return x.is_null()?std::optional<int64_t>{}:std::optional<int64_t>{time(x)};}
A PaymentProvider::pending(int64_t now){A out;for(auto& r:p_->db.rows("SELECT receipt FROM deliveries WHERE acked=0 AND due<=? ORDER BY due,id",A{now}))out.push_back(dec(r.at("receipt")));return out;}
void PaymentProvider::acknowledge(std::string_view id){Tx t(p_->db);p_->db.exec("UPDATE deliveries SET acked=1 WHERE id=?",A{std::string(id)});t.commit();}
J PaymentProvider::stop_lease(std::string_view id,int64_t now){
    auto& db=p_->db;Tx tx(db);auto r=p_->lease(id);
    if(r&&r->at("status")!=J("stopped")&&r->at("status")!=J("terminating")&&r->at("status")!=J("quarantined")){
        if(num(r->at("stuck")))db.exec("UPDATE leases SET status='stopping',stop_requested=COALESCE(stop_requested,?) WHERE request=?",A{now,std::string(id)});
        else db.exec("UPDATE leases SET status='stopped',stop_requested=COALESCE(stop_requested,?),ack_time=? WHERE request=?",A{now,now,std::string(id)});
    }
    auto response=p_->response(p_->lease(id));tx.commit();return response;
}
J PaymentProvider::watch_lease(std::string_view id,int64_t now,std::string_view action){
    auto& db=p_->db;Tx tx(db);auto r=p_->lease(id);
    if(r&&r->at("status")!=J("stopped")&&r->at("status")!=J("terminating")&&r->at("status")!=J("quarantined")){
        auto child=p_->children.find(id);
        if(!num(r->at("isolated"))||action!="terminate_if_isolated"||child==p_->children.end())db.exec("UPDATE leases SET status='quarantined' WHERE request=?",A{std::string(id)});
        else{
            auto code=child->second->terminate();
            if(!code)db.exec("UPDATE leases SET status='quarantined' WHERE request=?",A{std::string(id)});
            else db.exec("UPDATE leases SET status='terminating',terminate_requested=?,ack_due=?,exit_code=? WHERE request=?",A{now,add(now,1),int64_t(*code),std::string(id)});
        }
    }
    auto response=p_->response(p_->lease(id));tx.commit();return response;
}
J PaymentProvider::lease_ack(std::string_view id,int64_t now){
    auto& db=p_->db;Tx tx(db);auto r=p_->lease(id);
    if(r&&r->at("status")==J("terminating")&&time(r->at("ack_due"))<=now&&!r->at("exit_code").is_null())
        db.exec("UPDATE leases SET status='stopped',ack_time=? WHERE request=?",A{now,std::string(id)});
    auto response=p_->response(p_->lease(id));tx.commit();return response;
}
void PaymentProvider::replay_delivery(std::string_view id){Tx t(p_->db);p_->db.exec("UPDATE deliveries SET acked=0 WHERE id=?",A{std::string(id)});need(p_->db.changes()==1,"unknown delivery identity");t.commit();}
int64_t PaymentProvider::balance()const{return p_->balance();}
A PaymentProvider::requests()const{return decode_rows(p_->db.rows("SELECT * FROM requests ORDER BY first_time,id"),"payload");}
A PaymentProvider::debits()const{return p_->db.rows("SELECT key,amount,seq AS receipt,request FROM effects ORDER BY seq");}
A PaymentProvider::receipts()const{return decode_rows(p_->db.rows("SELECT * FROM deliveries ORDER BY due,id"),"receipt");}
A PaymentProvider::leases()const{return p_->db.rows("SELECT * FROM leases ORDER BY request");}
J PaymentProvider::report()const{return O{{"balance",balance()},{"requests",requests()},{"debits",debits()},{"receipts",receipts()},{"leases",leases()}};}
J PaymentProvider::child_status(std::string_view id){
    auto i=p_->children.find(id);if(i==p_->children.end())return O{{"owned",false}};
    auto code=i->second->poll();O out;out.emplace("owned",true);out.emplace("pid",int64_t(i->second->pid));out.emplace("running",!code.has_value());if(code)out.emplace("exit_code",*code);else out.emplace("exit_code",J());return out;
}
}
