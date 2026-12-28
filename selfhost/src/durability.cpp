#include "durability.hpp"
#include "sqlite_local.hpp"
#include "vm.hpp"
#include "versions.hpp"
#include "digest.hpp"
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>
#include <algorithm>
#include <cerrno>
#include <climits>
#include <set>
#include <map>
#include <vector>

namespace bind::durable {
namespace {
using O=Json::Object;using A=Json::Array;using J=Json;using sql::Db;using sql::Tx;
constexpr std::string_view ROOT="root",ACTIVE="Active",EXPIRED="Expired",CLOSED="Closed",TTL="__durable_ttl__";
[[noreturn]] void fail(std::string m){throw Error("E_DURABLE",std::move(m));}
void need(bool ok,std::string m){if(!ok)fail(std::move(m));}
bool ident(const J& x){return x.is_text()&&!x.as_text().empty();}
const J null{};
const J root_token("root");
const J& get(const J& x,std::string_view k,const J& fallback=null){if(!x.is_object())fail("expected protocol record");return x.contains(k)?x.at(k):fallback;}
const J& req(const J& x,std::string_view k){need(x.is_object()&&x.contains(k),"missing protocol field: "+std::string(k));return x.at(k);}
std::string str(const J& x){need(ident(x),"expected nonempty protocol identity");return x.as_text();}
int64_t integer(const J& x){need(x.is_int(),"expected integer");return x.as_int();}
int64_t millis(const J& x){auto t=integer(x);need(t>=0,"negative virtual time");return t;}
int64_t plus(int64_t a,int64_t b){need(a>=0&&b>=0&&b<=INT64_MAX-a,"virtual time overflow");return a+b;}
std::string token(const J& x){need(ident(x)||x.is_int(),"context identity must be nonempty text or integer");return dump(x);}
J decode(const J& x){return x.is_null()?J():parse(x.as_text());}
J enc(const J& x){return J(dump(x));}
bool includes(const J& a,const J& x){need(a.is_array(),"invalid subscription list");return std::find(a.as_array().begin(),a.as_array().end(),x)!=a.as_array().end();}
bool yes(const J& x){return x.is_bool()&&x.as_bool();}
J row( Db& d,std::string_view q,const A& args,std::string m){auto x=d.one(q,args);need(bool(x),std::move(m));return *x;}
J with_decoded(J x,std::initializer_list<std::string_view> names){for(auto name:names)x.at(name)=decode(x.at(name));return x;}
A decode_rows(A rows,std::initializer_list<std::string_view> names){for(auto& x:rows)x=with_decoded(std::move(x),names);return rows;}
struct WriterLock {
    int fd=-1;
    explicit WriterLock(const std::string& path){
        if(path==":memory:")return;
        need(!path.empty()&&path.find('\0')==std::string::npos,"invalid journal path");
        // Lock the actual main database inode, not a path-derived sidecar
        // that could be bypassed through a hard link or alternate path.
        fd=::open(path.c_str(),O_CREAT|O_RDWR|O_CLOEXEC|O_NOFOLLOW,0600);
        if(fd<0)fail("could not open journal writer lock");
        if(::flock(fd,LOCK_EX|LOCK_NB)<0){::close(fd);fd=-1;fail("durable journal already has an active writer or lock unavailable");}
    }
    ~WriterLock(){if(fd>=0)::close(fd);}
};
const char* schema=R"SQL(
CREATE TABLE IF NOT EXISTS metadata(k TEXT PRIMARY KEY,v TEXT NOT NULL);
INSERT OR IGNORE INTO metadata VALUES('now','0');
CREATE TABLE IF NOT EXISTS versions(id TEXT PRIMARY KEY,graph TEXT NOT NULL,snapshot TEXT,content_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS roots(id TEXT PRIMARY KEY,version TEXT NOT NULL,state TEXT,reconcile TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS contexts(root TEXT NOT NULL,token TEXT NOT NULL,parent TEXT,phase TEXT NOT NULL CHECK(phase IN ('Active','Expired','Closed')),created INTEGER NOT NULL,expired INTEGER,ttl INTEGER,closed INTEGER,deadline INTEGER,PRIMARY KEY(root,token));
CREATE INDEX IF NOT EXISTS ctx_parent ON contexts(root,parent);
CREATE TABLE IF NOT EXISTS inbox(seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,root TEXT NOT NULL,ctx TEXT NOT NULL,due INTEGER NOT NULL,priority INTEGER NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL,source TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',note TEXT,processed_at INTEGER);
CREATE INDEX IF NOT EXISTS inbox_due ON inbox(status,due,priority,seq);
CREATE TABLE IF NOT EXISTS intents(id TEXT PRIMARY KEY,root TEXT NOT NULL,ctx TEXT NOT NULL,endpoint TEXT NOT NULL,op_key TEXT NOT NULL,payload TEXT NOT NULL,meta TEXT NOT NULL,kind TEXT NOT NULL,priorities TEXT NOT NULL,allow_expired TEXT NOT NULL,allow_closed TEXT NOT NULL,created INTEGER NOT NULL,status TEXT NOT NULL,local_live INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS leases(intent TEXT PRIMARY KEY,root TEXT NOT NULL,ctx TEXT NOT NULL,policy TEXT NOT NULL,status TEXT NOT NULL,stop_requested INTEGER,watch_due INTEGER,terminate_requested INTEGER,ack_due INTEGER,released_at INTEGER,evidence TEXT);
CREATE TABLE IF NOT EXISTS operations(root TEXT NOT NULL,op_key TEXT NOT NULL,version TEXT NOT NULL,endpoint TEXT NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL,receipt_id TEXT,PRIMARY KEY(root,op_key));
CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,root TEXT,intent TEXT NOT NULL,envelope TEXT NOT NULL,status TEXT NOT NULL,note TEXT);
CREATE TABLE IF NOT EXISTS outputs(seq INTEGER PRIMARY KEY AUTOINCREMENT,root TEXT NOT NULL,time INTEGER NOT NULL,name TEXT NOT NULL,value TEXT NOT NULL);
)SQL";
}
std::string hash_json(const J& value){return sha256_bytes(dump(value));}
struct DurableRuntime::Impl {
    WriterLock lock;
    mutable Db db;
    std::shared_ptr<Service> service;
    Fault fault;
    uint64_t budget;
    // Content-addressed immutable program cache is an optimization only. Each
    // activation revalidates persisted graph bytes and pinned identity before
    // using the cache; no process memory is required for restart.
    std::map<std::string,std::shared_ptr<const Program>,std::less<>> programs;
    Impl(std::string path,std::shared_ptr<Service> svc,Fault f,uint64_t b):lock(path),db(path),service(std::move(svc)),fault(std::move(f)),budget(b){need(bool(service)&&budget>0,"invalid durable configuration");db.script(schema);}
    void crash(std::string_view point){if(fault)fault(point);}
    int64_t now()const{auto v=db.scalar("SELECT v FROM metadata WHERE k='now'");need(v.is_text(),"missing journal clock");auto text=v.as_text();size_t parsed=0;auto t=std::stoll(text,&parsed);need(parsed==text.size()&&t>=0,"invalid journal clock");return t;}
    void set_now(int64_t t){db.exec("UPDATE metadata SET v=? WHERE k='now'",A{std::to_string(t)});}
    std::optional<std::string> head()const{auto v=db.scalar("SELECT v FROM metadata WHERE k='head'");return v.is_null()?std::optional<std::string>{}:std::optional<std::string>{str(v)};}
    J context(const J& root,const J& ctx){return row(db,"SELECT * FROM contexts WHERE root=? AND token=?",A{root,token(ctx)},"unknown context identity");}
    J root(const J& r){return row(db,"SELECT * FROM roots WHERE id=?",A{r},"unknown root");}
    bool active_chain(const J& r,const J& ctx){
        auto current=context(r,ctx);std::set<std::string> seen;
        for(;;){if(current.at("phase")!=J(std::string(ACTIVE)))return false;
            need(seen.insert(str(current.at("token"))).second,"context ancestry cycle");
            if(current.at("parent").is_null())return current.at("token")==J(token(root_token));
            current=context(r,decode(current.at("parent")));
        }
    }
    void enqueue(const J& id,const J& r,const J& ctx,int64_t due,int64_t rank,const J& kind,const J& payload,const J& source){
        need(ident(id)&&ident(kind),"invalid event identity");need(due>=0,"invalid event due");context(r,ctx);
        db.exec("INSERT INTO inbox(id,root,ctx,due,priority,kind,payload,source) VALUES(?,?,?,?,?,?,?,?)",A{id,r,token(ctx),due,rank,kind,enc(payload),source});
    }
    std::string publish(const J& graph,const J& snapshot=J()){
        auto program=std::make_shared<const Program>(lower(graph));auto content=hash_json(graph);auto vid=snapshot.is_null()?content:hash_json(snapshot);
        auto encoded=enc(graph), saved=snapshot.is_null()?J():enc(snapshot);
        Tx tx(db);db.exec("INSERT OR IGNORE INTO versions VALUES(?,?,?,?)",A{vid,encoded,saved,content});
        auto v=row(db,"SELECT * FROM versions WHERE id=?",A{vid},"version unavailable");
        need(v.at("graph")==encoded&&v.at("snapshot")==saved&&v.at("content_hash")==J(content),"version identity collision");
        db.exec("INSERT INTO metadata(k,v) VALUES('head',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",A{vid});tx.commit();
        programs[vid]=std::move(program);return vid;
    }
    void open(const J& r,const J& cmd,int64_t t){
        auto ctx=req(cmd,"context");auto parent=get(cmd,"parent",root_token);
        need(active_chain(r,parent),"parent not active");
        J deadline=cmd.contains("timeout")?J(plus(t,millis(cmd.at("timeout")))):J();
        db.exec("INSERT INTO contexts(root,token,parent,phase,created,deadline) VALUES(?,?,?,?,?,?)",A{r,token(ctx),token(parent),std::string(ACTIVE),t,deadline});
    }
    void request_lease_stop(const J& r,const J& ctx,int64_t t,bool expiring=false){
        auto rows=db.rows("SELECT l.*,i.status AS intent_status,i.allow_expired FROM leases l JOIN intents i ON i.id=l.intent WHERE l.root=? AND l.ctx=? AND l.status IN ('pending','active')",A{r,token(ctx)});
        for(auto& l:rows){auto policy=decode(l.at("policy"));if(expiring&&yes(policy.at("retain_on_expired"))&&!decode(l.at("allow_expired")).as_array().empty()&&l.at("intent_status")==J("sent"))continue;
            db.exec("UPDATE leases SET status='stop_pending',stop_requested=? WHERE intent=?",A{t,l.at("intent")});}
    }
    void close_context(const J& r,const J& ctx,int64_t t){
        context(r,ctx);A keys{token(ctx)};
        for(size_t i=0;i<keys.size();++i){auto children=db.rows("SELECT token FROM contexts WHERE root=? AND parent=?",A{r,keys[i]});for(auto& c:children)keys.push_back(c.at("token"));}
        for(auto& k:keys){db.exec("UPDATE contexts SET phase='Closed',closed=? WHERE root=? AND token=? AND phase!='Closed'",A{t,r,k});
            db.exec("UPDATE intents SET local_live=0,status=CASE WHEN status='pending' THEN 'suppressed' ELSE status END WHERE root=? AND ctx=?",A{r,k});request_lease_stop(r,decode(k),t);}
    }
    void expire(const J& r,const J& ctx,int64_t ttl,int64_t t,const std::string& id){
        need(context(r,ctx).at("phase")==J(std::string(ACTIVE)),"only active context may expire");auto due=plus(t,ttl);
        db.exec("UPDATE contexts SET phase='Expired',expired=?,ttl=? WHERE root=? AND token=?",A{t,due,r,token(ctx)});
        db.exec("UPDATE intents SET status='suppressed',local_live=0 WHERE root=? AND ctx=? AND status='pending'",A{r,token(ctx)});
        request_lease_stop(r,ctx,t,true);enqueue(id+":ttl:"+hash_json(ctx),r,ctx,due,100,std::string(TTL),J(),"system");
    }
    void dispatch(const J& r,const std::string& id,const J& cmd,int64_t t){
        auto ctx=get(cmd,"context",root_token);auto current=context(r,ctx);
        need(active_chain(r,ctx)&&(current.at("deadline").is_null()||t<integer(current.at("deadline"))),"expired or closed context cannot dispatch");
        auto endpoint=str(req(cmd,"endpoint")),key=str(req(cmd,"operation_key")),kind=str(req(cmd,"receipt_kind"));auto payload=enc(req(cmd,"payload"));
        auto priorities=get(cmd,"priorities",J(O{})),late=get(cmd,"allow_expired",J(A{})),closed=get(cmd,"allow_closed",J(A{}));
        need(priorities.is_object(),"invalid receipt priorities");for(auto& [k,v]:priorities.as_object())need(!k.empty()&&v.is_int(),"invalid receipt priority");
        for(auto& x:{late,closed}){need(x.is_array(),"invalid explicit receipt subscriptions");for(auto& item:x.as_array())need(ident(item),"invalid explicit receipt subscription");}
        auto version=root(r).at("version");
        db.exec("INSERT OR IGNORE INTO operations VALUES(?,?,?,?,?,?,NULL)",A{r,key,version,endpoint,payload,"unknown"});
        auto op=row(db,"SELECT * FROM operations WHERE root=? AND op_key=?",A{r,key},"missing operation");
        need(op.at("payload")==payload&&op.at("endpoint")==J(endpoint)&&op.at("version")==version,"operation key cannot change endpoint, payload or version");
        need(op.at("status")==J("unknown"),"terminal operation cannot dispatch again");
        db.exec("INSERT INTO intents VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)",A{id,r,token(ctx),endpoint,key,payload,enc(get(cmd,"metadata")),kind,enc(priorities),enc(late),enc(closed),t,"pending"});
        if(cmd.contains("lease")){auto policy=cmd.at("lease");need(policy.is_object()&&policy.as_object().size()==3&&policy.contains("watchdog_ms")&&policy.contains("retain_on_expired")&&policy.contains("watch_action")&&policy.at("retain_on_expired").is_bool()&&(policy.at("watch_action")==J("quarantine")||policy.at("watch_action")==J("terminate_if_isolated")),"invalid external lease policy");
            millis(policy.at("watchdog_ms"));db.exec("INSERT INTO leases(intent,root,ctx,policy,status) VALUES(?,?,?,?,'pending')",A{id,r,token(ctx),enc(policy)});}
    }
    void resolve(const J& r,const J& cmd,const J& event){
        auto evidence=get(event,"receipt");need(evidence.is_object()&&yes(get(evidence,"authorized"))&&yes(get(evidence,"terminal")),"resolution requires an authorized terminal receipt");
        auto key=req(cmd,"operation_key"),status=req(cmd,"status");need(key==req(evidence,"operation_key")&&(status==J("confirmed")||status==J("failed"))&&(status==J("confirmed"))==yes(get(evidence,"success")),"resolution receipt mismatch");
        auto op=row(db,"SELECT * FROM operations WHERE root=? AND op_key=?",A{r,key},"unknown operation");auto previous=op.at("status"),rid=get(evidence,"receipt_id");
        need(status!=J("confirmed")||ident(rid),"confirmed receipt needs stable external receipt identity");bool same=previous==status&&op.at("receipt_id")==rid;
        db.exec("UPDATE operations SET status=?,receipt_id=? WHERE root=? AND op_key=?",A{previous==J("unknown")||same?status:J("conflict"),previous==J("unknown")?rid:op.at("receipt_id"),r,key});
    }
    J activate(const J& r,const J& event){
        auto vid=str(r.at("version"));auto v=row(db,"SELECT * FROM versions WHERE id=?",A{vid},"pinned graph missing");
        auto graph=decode(v.at("graph"));need(hash_json(graph)==str(v.at("content_hash")),"pinned graph hash mismatch");uint64_t revision=1;
        if(!v.at("snapshot").is_null()){
            auto snapshot=decode(v.at("snapshot"));need(hash_json(snapshot)==vid,"version transport hash mismatch");
            need(snapshot.contains("graph")&&snapshot.at("graph")==graph,"snapshot graph mismatch");
            // The VersionStore envelope verification is integrated by the
            // exact native snapshot API (see publish_snapshot below).
            verify_snapshot(snapshot);revision=uint64_t(integer(snapshot.at("revision")));
        }else need(hash_json(graph)==vid,"version content identity mismatch");
        auto& program=programs[vid];if(!program)program=std::make_shared<const Program>(lower(graph));
        auto phase=context(r.at("id"),root_token).at("phase");auto state=decode(r.at(phase==J(std::string(CLOSED))?"reconcile":"state"));
        VM machine(program,Limits{budget,65536},{},revision);auto result=to_json(machine.call(str(graph.at("entry")),{{"state",from_json(state)},{"event",from_json(event)}}));
        need(result.is_object()&&result.contains("state")&&result.contains("commands")&&result.at("commands").is_array()&&(result.as_object().size()==2||(result.as_object().size()==3&&result.contains("reconcile"))),"invalid durable activation result");
        return result;
    }
    static void verify_snapshot(const J& snapshot);
    void command_fields(const J& cmd,const std::string& op){
        using S=std::set<std::string,std::less<>>;using P=std::pair<S,S>;
        static const std::map<std::string,P,std::less<>> schema={
            {"open",{{"context"},{"parent","timeout"}}},{"schedule",{{"after","kind"},{"context","priority","payload"}}},
            {"dispatch",{{"endpoint","operation_key","payload","receipt_kind"},{"context","metadata","priorities","allow_expired","allow_closed","lease"}}},
            {"expire",{{"context","ttl"},{}}},{"close",{{},{"context"}}},{"emit",{{"name"},{"value"}}},{"resolve",{{"operation_key","status"},{}}}};
        auto it=schema.find(op);need(it!=schema.end(),"unknown durable graph command: "+op);
        for(auto& k:it->second.first)need(cmd.contains(k),"missing command field: "+k);
        for(auto& [k,v]:cmd.as_object())need(k=="op"||it->second.first.contains(k)||it->second.second.contains(k),"unknown command field: "+k);
    }
    std::pair<J,J> event(const J& x){
        auto r=x.at("root"),ctx=decode(x.at("ctx"));auto t=std::max(integer(x.at("due")),now());
        auto phase=context(r,ctx).at("phase"),root_phase=context(r,root_token).at("phase");bool active_at_event=active_chain(r,ctx);
        if(x.at("source")==J("system")){
            need(x.at("kind")==J(std::string(TTL)),"invalid system event");if(phase==J(std::string(EXPIRED)))close_context(r,ctx,t);
            if(ctx==root_token&&context(r,root_token).at("phase")==J(std::string(CLOSED)))db.exec("UPDATE roots SET state=NULL WHERE id=?",A{r});
            return {"consumed","TTL release; operation outcome retained separately"};
        }
        auto receipt=x.at("source")==J("receipt")?decode(x.at("payload")):J();
        if(!receipt.is_null()){
            auto intent=row(db,"SELECT * FROM intents WHERE id=?",A{req(receipt,"intent_id")},"receipt intent missing");
            if(!yes(req(receipt,"authorized"))&&phase!=J(std::string(ACTIVE)))return {"ignored","invalid late receipt"};
            if(phase==J(std::string(EXPIRED))&&!includes(decode(intent.at("allow_expired")),req(receipt,"outcome")))return {"ignored","expired receipt has no subscription"};
            if((phase==J(std::string(CLOSED))||root_phase==J(std::string(CLOSED)))&&!includes(decode(intent.at("allow_closed")),req(receipt,"outcome")))return {"ignored","closed receipt has no subscription"};
            if(!db.one("SELECT 1 FROM versions WHERE id=?",A{root(r).at("version")}))return {"ignored","retired version; receipt retained for independent reconciliation"};
        }else if(!active_at_event)return {"ignored","nonactive context cannot consume local work"};
        J event=O{{"id",x.at("id")},{"kind",x.at("kind")},{"payload",decode(x.at("payload"))},{"context",ctx},{"phase",phase},{"root_phase",root_phase},{"now",t},{"due",x.at("due")},{"source",x.at("source")},{"receipt",receipt}};
        auto result=activate(root(r),event);size_t i=0;
        for(auto& cmd:result.at("commands").as_array()){
            auto op=str(req(cmd,"op")),id=str(x.at("id"))+":"+std::to_string(i++);command_fields(cmd,op);
            if(op=="open"||op=="schedule"||op=="dispatch")need(phase==J(std::string(ACTIVE))&&root_phase==J(std::string(ACTIVE))&&active_at_event,"expired/closed activation cannot initiate work");
            if(op=="open")open(r,cmd,t);
            else if(op=="schedule"){auto dest=get(cmd,"context",root_token);need(active_chain(r,dest),"cannot schedule work for inactive context");enqueue(id,r,dest,plus(t,millis(req(cmd,"after"))),integer(get(cmd,"priority",J(10))),req(cmd,"kind"),get(cmd,"payload"),"local");}
            else if(op=="dispatch")dispatch(r,id,cmd,t);
            else if(op=="expire")expire(r,req(cmd,"context"),millis(req(cmd,"ttl")),t,id);
            else if(op=="close")close_context(r,get(cmd,"context",root_token),t);
            else if(op=="emit")db.exec("INSERT INTO outputs(root,time,name,value) VALUES(?,?,?,?)",A{r,t,str(req(cmd,"name")),enc(get(cmd,"value"))});
            else if(op=="resolve")resolve(r,cmd,event);
        }
        if(context(r,root_token).at("phase")==J(std::string(CLOSED)))db.exec("UPDATE roots SET state=NULL,reconcile=? WHERE id=?",A{enc(get(result,"reconcile",result.at("state"))),r});
        else db.exec("UPDATE roots SET state=?,reconcile=? WHERE id=?",A{enc(result.at("state")),enc(get(result,"reconcile")),r});
        return {"consumed",J()};
    }
    void process(const J& x,int64_t t){
        Tx tx(db);set_now(std::max(now(),t));auto [status,note]=event(x);
        db.exec("UPDATE inbox SET status=?,note=?,processed_at=? WHERE id=?",A{status,note,now(),x.at("id")});
        if(x.at("source")==J("receipt"))db.exec("UPDATE receipts SET status=?,note=? WHERE id=?",A{status,note,str(x.at("id")).substr(8)});
        crash("before_event_commit");tx.commit();
    }
    void flush(){
        auto pending=db.rows("SELECT * FROM intents WHERE status='pending' ORDER BY created,id");
        for(auto& x:pending){auto r=x.at("root"),ctx=decode(x.at("ctx"));auto current=context(r,ctx);auto op=db.one("SELECT status FROM operations WHERE root=? AND op_key=?",A{r,x.at("op_key")});
            if(!op||op->at("status")!=J("unknown")||!active_chain(r,ctx)||(!current.at("deadline").is_null()&&now()>=integer(current.at("deadline")))){
                Tx tx(db);db.exec("UPDATE intents SET status='suppressed',local_live=0 WHERE id=?",A{x.at("id")});request_lease_stop(r,ctx,now());tx.commit();continue;}
            J intent=O{{"id",x.at("id")},{"root",r},{"context",ctx},{"endpoint",x.at("endpoint")},{"operation_key",x.at("op_key")},{"payload",decode(x.at("payload"))},{"metadata",decode(x.at("meta"))},{"time",now()}};
            auto lease=db.one("SELECT policy FROM leases WHERE intent=?",A{x.at("id")});if(lease)intent.as_object()["lease"]=decode(lease->at("policy"));
            service->submit(intent);crash("after_external_submit");
            Tx tx(db);db.exec("UPDATE intents SET status='sent' WHERE id=? AND status='pending'",A{x.at("id")});db.exec("UPDATE leases SET status='active' WHERE intent=? AND status='pending'",A{x.at("id")});tx.commit();
        }
    }
    void ingest(int64_t t){
        for(auto envelope:service->pending(t)){auto rid=str(req(envelope,"delivery_id")),id=str(req(envelope,"intent_id"));auto due=millis(req(envelope,"due"));
            need(due<=t&&req(envelope,"terminal").is_bool()&&req(envelope,"success").is_bool(),"invalid external receipt evidence");
            auto raw=enc(envelope);
            {
                Tx tx(db);auto prior=db.one("SELECT envelope FROM receipts WHERE id=?",A{rid});
                if(prior)need(prior->at("envelope")==raw,"same delivery ID has different bytes");
                else{
                    auto intent=db.one("SELECT * FROM intents WHERE id=?",A{id});
                    if(!intent)db.exec("INSERT INTO receipts VALUES(?,?,?,?,?,?)",A{rid,J(),id,raw,"ignored","unknown external intent"});
                    else{
                        bool auth=get(envelope,"endpoint")==intent->at("endpoint")&&get(envelope,"operation_key")==intent->at("op_key")&&enc(get(envelope,"payload"))==intent->at("payload");
                        envelope.as_object()["authorized"]=J(auth);envelope.as_object()["metadata"]=decode(intent->at("meta"));
                        if(!auth){envelope.as_object()["outcome"]="invalid_receipt";envelope.as_object()["terminal"]=false;envelope.as_object()["success"]=false;}
                        auto outcome=str(req(envelope,"outcome"));db.exec("INSERT INTO receipts VALUES(?,?,?,?,?,?)",A{rid,intent->at("root"),id,raw,"queued",J()});
                        auto priorities=decode(intent->at("priorities"));auto rank=integer(get(priorities,outcome,J(20)));
                        enqueue("receipt:"+rid,intent->at("root"),decode(intent->at("ctx")),due,rank,intent->at("kind"),envelope,"receipt");
                        db.exec("UPDATE intents SET status='received',local_live=0 WHERE id=?",A{id});
                        if(context(intent->at("root"),decode(intent->at("ctx"))).at("phase")!=J(std::string(ACTIVE)))request_lease_stop(intent->at("root"),decode(intent->at("ctx")),t);
                    }
                }
                crash("before_receipt_commit");tx.commit();
            }
            crash("after_receipt_commit");service->acknowledge(rid);
        }
    }
    std::optional<int64_t> lease_due(){
        auto x=db.scalar("SELECT MIN(due) FROM (SELECT watch_due AS due FROM leases WHERE status='stopping' UNION ALL SELECT ack_due FROM leases WHERE status='terminating')");return x.is_null()?std::optional<int64_t>{}:millis(x);
    }
    void flush_leases(int64_t t){
        auto rows=db.rows("SELECT * FROM leases WHERE status='stop_pending' OR status='stopping' AND watch_due<=? OR status='terminating' AND ack_due<=? ORDER BY COALESCE(stop_requested,0),intent",A{t,t});
        for(auto& x:rows){auto policy=decode(x.at("policy"));auto current=str(x.at("status")),id=str(x.at("intent"));
            J response=current=="stop_pending"?service->stop_lease(id,t):current=="stopping"?service->watch_lease(id,t,str(policy.at("watch_action"))):service->lease_ack(id,t);
            auto status=str(req(response,"status"));need(status=="stopped"||status=="absent"||status=="pending"||status=="terminating"||status=="quarantined","invalid external lease acknowledgment");
            auto evidence=enc(response);crash("after_lease_action");Tx tx(db);
            if(status=="stopped"||status=="absent")db.exec("UPDATE leases SET status='released',released_at=?,evidence=? WHERE intent=?",A{t,evidence,id});
            else if(status=="quarantined")db.exec("UPDATE leases SET status='quarantined',evidence=? WHERE intent=?",A{evidence,id});
            else if(status=="terminating"){
                auto due=std::max(t,millis(req(response,"ack_due"))),terminated=millis(get(response,"terminate_requested",J(t)));need(terminated<=t,"invalid external termination time");
                if(current=="terminating"&&due<=t)db.exec("UPDATE leases SET status='quarantined',evidence=? WHERE intent=?",A{evidence,id});
                else db.exec("UPDATE leases SET status='terminating',terminate_requested=COALESCE(terminate_requested,?),ack_due=?,evidence=? WHERE intent=?",A{terminated,due,evidence,id});
            }else if(current=="stop_pending")db.exec("UPDATE leases SET status='stopping',watch_due=?,evidence=? WHERE intent=?",A{std::max(t,plus(millis(x.at("stop_requested")),millis(policy.at("watchdog_ms")))),evidence,id});
            else db.exec("UPDATE leases SET status='quarantined',evidence=? WHERE intent=?",A{evidence,id});
            tx.commit();
        }
    }
};
void DurableRuntime::Impl::verify_snapshot(const J& snapshot){
    auto restored=VersionStore::restore_snapshot(snapshot);need(bool(restored),"snapshot restore failed");
    auto v=restored->pin();need(v.graph&&*v.graph==req(snapshot,"graph")&&v.revision==uint64_t(integer(req(snapshot,"revision"))),"restored immutable version mismatch");
}
DurableRuntime::DurableRuntime(std::string path,std::shared_ptr<Service> svc,Fault f,uint64_t b):p_(std::make_unique<Impl>(std::move(path),std::move(svc),std::move(f),b)){}
DurableRuntime::~DurableRuntime()=default;
int64_t DurableRuntime::now()const{return p_->now();}
std::optional<std::string> DurableRuntime::head()const{return p_->head();}
std::string DurableRuntime::publish(const J& graph){return p_->publish(graph);}
std::string DurableRuntime::publish_snapshot(const J& envelope){Impl::verify_snapshot(envelope);return p_->publish(req(envelope,"graph"),envelope);}
A DurableRuntime::versions()const{return p_->db.rows("SELECT id,content_hash FROM versions ORDER BY id");}
A DurableRuntime::collect_versions(){
    auto& db=p_->db;Tx tx(db);std::set<J,decltype([](const J& a,const J& b){return dump(a)<dump(b);})> keep;
    if(auto h=head())keep.insert(*h);
    for(auto& x:db.rows("SELECT DISTINCT r.version AS id FROM roots r JOIN contexts c ON c.root=r.id WHERE c.phase!='Closed'"))keep.insert(x.at("id"));
    for(auto& x:db.rows("SELECT DISTINCT version AS id FROM operations WHERE status IN ('unknown','conflict')"))keep.insert(x.at("id"));
    for(auto& x:db.rows("SELECT DISTINCT r.version AS id FROM roots r JOIN intents i ON i.root=r.id WHERE i.local_live=1"))keep.insert(x.at("id"));
    A removed;for(auto& x:db.rows("SELECT id FROM versions ORDER BY id"))if(!keep.contains(x.at("id"))){removed.push_back(x.at("id"));db.exec("DELETE FROM versions WHERE id=?",A{x.at("id")});}
    tx.commit();for(auto& id:removed)p_->programs.erase(str(id));return removed;
}
std::string DurableRuntime::start(std::string root,const J& state,std::optional<std::string> version,std::string event,J payload,int64_t rank){
    need(!root.empty(),"invalid root identity");auto selected=version?version:head();need(bool(selected),"missing pinned version");
    auto& db=p_->db;Tx tx(db);
    need(bool(db.one("SELECT 1 FROM versions WHERE id=?",A{*selected})),"missing pinned version");
    db.exec("INSERT INTO roots VALUES(?,?,?,?)",A{root,*selected,enc(state),enc(J())});
    db.exec("INSERT INTO contexts(root,token,parent,phase,created) VALUES(?,?,?,?,?)",A{root,token(root_token),J(),std::string(ACTIVE),now()});
    p_->enqueue("start:"+root,root,root_token,now(),rank,event,payload,"external");tx.commit();return root;
}
std::string DurableRuntime::post(std::string root,std::string kind,J payload,std::optional<int64_t> at,int64_t rank,std::optional<std::string> event_id,J context){
    auto t=at.value_or(now());need(t>=now(),"cannot schedule a new event in the past");
    auto id=event_id.value_or("event:"+hash_json(A{root,context,t,rank,kind,payload}));
    Tx tx(p_->db);p_->enqueue(id,root,context,t,rank,kind,payload,"external");tx.commit();return id;
}
uint64_t DurableRuntime::run_until(int64_t until,uint64_t max_events){
    need(until>=now(),"clock cannot rewind");uint64_t processed=0;auto& db=p_->db;
    auto process=[&](const J& x,int64_t t){need(processed<max_events,"durable event budget exhausted");p_->process(x,t);++processed;};
    for(;;){
        if(db.one("SELECT v FROM metadata WHERE k='catchup'")){
            p_->ingest(now());p_->flush_leases(now());
            auto x=db.one("SELECT * FROM inbox WHERE status='pending' AND due<=? ORDER BY due,priority,seq LIMIT 1",A{now()});
            if(x){process(*x,now());continue;}
            Tx tx(db);db.exec("DELETE FROM metadata WHERE k='catchup'");tx.commit();
        }
        p_->flush();p_->flush_leases(now());p_->ingest(now());p_->flush_leases(now());
        auto local=db.one("SELECT * FROM inbox WHERE status='pending' ORDER BY due,priority,seq LIMIT 1");
        auto remote=p_->service->next_due(),lease=p_->lease_due();std::optional<int64_t> due;
        for(auto t:{local?std::optional<int64_t>{millis(local->at("due"))}:std::optional<int64_t>{},remote,lease}){
            if(t){need(*t>=0,"invalid external due");if(!due||*t<*due)due=t;}
        }
        if(!due||*due>until)break;
        auto t=std::max(now(),*due);p_->ingest(t);
        auto x=db.one("SELECT * FROM inbox WHERE status='pending' AND due<=? ORDER BY due,priority,seq LIMIT 1",A{t});
        if(x)process(*x,t);
        else{
            need(lease&&*lease<=t,"external service did not provide advertised due receipt");
            {Tx tx(db);p_->set_now(t);tx.commit();}
            p_->flush_leases(t);
        }
    }
    {Tx tx(db);p_->set_now(until);tx.commit();}
    return processed;
}
void DurableRuntime::resume_at(int64_t t){
    need(t>=now(),"clock cannot rewind");Tx tx(p_->db);p_->set_now(t);p_->db.exec("INSERT INTO metadata(k,v) VALUES('catchup',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",A{std::to_string(t)});tx.commit();
}
A DurableRuntime::events(std::string_view r)const{return decode_rows(p_->db.rows("SELECT * FROM inbox WHERE root=? ORDER BY due,priority,seq",A{std::string(r)}),{"ctx","payload"});}
A DurableRuntime::outputs(std::string_view r)const{return decode_rows(p_->db.rows("SELECT name,value,time FROM outputs WHERE root=? ORDER BY seq",A{std::string(r)}),{"value"});}
A DurableRuntime::intents(std::string_view r)const{return decode_rows(p_->db.rows("SELECT * FROM intents WHERE root=? ORDER BY created,id",A{std::string(r)}),{"ctx","payload","meta"});}
A DurableRuntime::contexts(std::string_view r)const{return decode_rows(p_->db.rows("SELECT * FROM contexts WHERE root=? ORDER BY created,token",A{std::string(r)}),{"token","parent"});}
A DurableRuntime::leases(std::string_view r)const{return decode_rows(p_->db.rows("SELECT * FROM leases WHERE root=? ORDER BY intent",A{std::string(r)}),{"ctx","policy","evidence"});}
A DurableRuntime::operations(std::string_view r)const{return decode_rows(p_->db.rows("SELECT * FROM operations WHERE root=? ORDER BY op_key",A{std::string(r)}),{"payload"});}
A DurableRuntime::receipts(std::string_view r)const{return decode_rows(p_->db.rows("SELECT * FROM receipts WHERE root=? ORDER BY id",A{std::string(r)}),{"envelope"});}
J DurableRuntime::root(std::string_view r)const{return with_decoded(p_->root(std::string(r)),{"state","reconcile"});}
J DurableRuntime::report(std::string_view r)const{return O{{"root",root(r)},{"events",events(r)},{"outputs",outputs(r)},{"intents",intents(r)},{"contexts",contexts(r)},{"leases",leases(r)},{"operations",operations(r)},{"receipts",receipts(r)},{"now",now()},{"head",head()?J(*head()):J()},{"versions",versions()}};}
}
