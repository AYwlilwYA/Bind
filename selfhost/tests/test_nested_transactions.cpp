// Independent native tests adapted from frozen VR concurrency.py. No Python
// execution or mock threads; test observed CellStore state and real receipts.
#include "scheduler.hpp"
#include <iostream>
#include <latch>
#include <barrier>
#include <chrono>
#include <optional>
#include <atomic>
#include <thread>

using namespace bind;
using namespace bind::sched;
using namespace std::chrono_literals;
namespace {
size_t assertions=0;
void expect(bool b,const char* what){++assertions;if(!b)throw std::runtime_error(what);}
template<class F> std::string rejection(F&& f){try{f();return "unexpected success";}catch(const Error& e){return e.code;}}
template<class F> void trap(F&& f,const char* code){expect(rejection(std::forward<F>(f))==code,code);}
Value n(int64_t x){return Value::i64(x);}
Value list(std::initializer_list<int64_t> args){Value::List out;for(auto x:args)out.push_back(n(x));return Value::list(std::move(out));}
int64_t read(CellStore& s,std::string_view key){return s.read(key).as_i64();}
std::pair<uint64_t,int64_t> observed(CellStore& s,std::string_view key){auto [v,x]=s.read_version(key);return {v,x.as_i64()};}
void original_nested(){
    CellStore s,other;s.create("a",list({1}));s.create("b",n(0));other.create("x",n(0));
    auto detached=s.read("a").as_list();detached.push_back(n(9));expect(s.read("a").as_list().size()==1,"immutable value detached");
    std::optional<CellView> saved_outer,saved_child,failed_child;
    auto token=std::make_shared<CancelToken>();
    auto result=s.transaction([&](CellView& tx){
        saved_outer=tx;tx.write("b",n(2));
        auto nested=s.transaction([&](CellView& inner){
            saved_child=inner;inner.write("a",list({3}));return n(7);
        });
        expect(!nested.committed&&nested.attempts==0&&nested.reads.empty()&&nested.writes.empty()&&nested.value.as_i64()==7,"nested success is not commit evidence");
        expect(token->commits()==0,"nested success cannot publish");
        trap([&]{saved_child->write("a",list({99}));},"E_TRANSACTION");
        try{s.transaction([&](CellView& inner)->Value{failed_child=inner;inner.write("a",list({4}));inner.read("b");throw std::runtime_error("rollback nested");});expect(false,"nested failure not thrown");}catch(const std::runtime_error& e){expect(std::string(e.what())=="rollback nested","unexpected nested exception");}
        trap([&]{failed_child->read("a");},"E_TRANSACTION");
        expect(to_json(tx.read("a"))==Json(Json::Array{3}),"nested rollback restores prior staged value");
        expect(to_json(s.read("a"))==Json(Json::Array{3}),"own store read cannot bypass staging");
        trap([&]{other.transaction([](CellView& x){x.write("x",n(1));return Value();});},"E_REENTRY");
        trap([&]{other.read("x");},"E_REENTRY");
        trap([&]{s.read_version("a");},"E_TRANSACTION");
        trap([&]{s.create("new",n(0));},"E_TRANSACTION");
        trap([&]{other.create("new",n(0));},"E_TRANSACTION");
        trap([&]{s.roots();},"E_TRANSACTION");
        trap([&]{s.begin();},"E_REENTRY");
        trap([&]{other.begin();},"E_REENTRY");
        trap([&]{s.transaction([](CellView&){return n(0);},std::make_shared<CancelToken>());},"E_REENTRY");
        trap([&]{s.transaction([](CellView&){return n(0);},{},5,10ms);},"E_REENTRY");
        std::string error;std::thread foreign([&]{error=rejection([&]{tx.read("b");});});foreign.join();expect(error=="E_TRANSACTION","cross-thread view blocked");
        return n(42);
    },token);
    expect(result.committed&&result.attempts==1&&result.value.as_i64()==42,"outer committed");
    expect(result.writes==decltype(result.writes){{"a",1},{"b",1}},"both writes committed exactly once");
    expect(result.reads==decltype(result.reads){{"a",0},{"b",0}},"nested observed reads retained");
    expect(token->commits()==1,"only outer token commit");
    expect(to_json(s.read("a"))==Json(Json::Array{3})&&read(s,"b")==2&&read(other,"x")==0,"exact output cells");
    trap([&]{saved_outer->write("a",list({}));},"E_TRANSACTION");
    // Successful savepoints disappear with outer exception.
    try{s.transaction([&](CellView& tx)->Value{tx.write("a",list({}));s.transaction([](CellView& nested){nested.write("b",n(99));return Value();});throw std::runtime_error("outer abort");},token);expect(false,"outer abort not thrown");}catch(const std::runtime_error& e){expect(std::string(e.what())=="outer abort","wrong outer abort");}
    expect(to_json(s.read("a"))==Json(Json::Array{3})&&observed(s,"b")==std::pair<uint64_t,int64_t>{1,2}&&token->commits()==1,"outer abort leaked child");
    // A preexisting explicit transaction cannot bypass managed callback
    // reentry, even if it was created earlier on this same thread.
    auto old=other.begin();old.write("x",n(4));
    s.transaction([&](CellView&){trap([&]{old.try_commit();},"E_REENTRY");trap([&]{old.read("x");},"E_REENTRY");return n(0);});
    expect(read(other,"x")==0,"preexisting external tx cannot commit inside callback");expect(bool(old.try_commit())&&read(other,"x")==4,"low-level explicit API still works outside callbacks");
}
void nested_conflict(){
    CellStore s;s.create("a",n(0));s.create("observed",n(0));s.create("unrelated",n(9));
    std::latch first_read(1),changed(1);int attempts=0;std::optional<CallbackCommit> actual;auto token=std::make_shared<CancelToken>();
    std::thread worker([&]{
        actual=s.transaction([&](CellView& outer){
            ++attempts;auto base=outer.read("a").as_i64();
            // The failed child observed a changing value. Even though its
            // staged write rolls back, this read must invalidate outer commit.
            int64_t observed_value=-1;
            try{s.transaction([&](CellView& child)->Value{
                observed_value=child.read("observed").as_i64();child.write("observed",n(99));throw std::runtime_error("nested rollback");
            });}catch(const std::runtime_error&){}
            s.transaction([&](CellView& inner){inner.write("a",n(base+observed_value+1));return Value();});
            if(attempts==1){first_read.count_down();changed.wait();}
            return n(observed_value);
        },token);
    });
    first_read.wait();auto independent=s.transaction([](CellView& tx){tx.write("observed",n(5));return n(5);});changed.count_down();worker.join();
    expect(independent.committed&&observed(s,"observed")==std::pair<uint64_t,int64_t>{1,5},"independent commit real");
    expect(actual&&actual->committed&&actual->attempts==2&&attempts==2,"failed nested read caused actual outer conflict/retry");
    expect(actual->value.as_i64()==5&&observed(s,"a")==std::pair<uint64_t,int64_t>{1,6},"replayed transaction based on current observed value");
    expect(actual->reads.at("observed")==1&&actual->writes.size()==1&&actual->writes.at("a")==1,"dynamic read and write set exact");
    expect(observed(s,"unrelated")==std::pair<uint64_t,int64_t>{0,9}&&token->commits()==1,"no failed attempt publication");
}
void cancellation_and_deadline(){
    CellStore s;s.create("a",n(1));s.create("b",n(2));
    auto token=std::make_shared<CancelToken>();std::latch staged(1),release(1);std::string error;
    std::thread worker([&]{error=rejection([&]{s.transaction([&](CellView& tx){
        tx.write("a",n(5));s.transaction([](CellView& inner){inner.write("b",n(9));return n(9);});staged.count_down();release.wait();return n(1);
    },token);});});
    staged.wait();expect(token->cancel(),"cancel staged transaction");release.count_down();worker.join();
    expect(error=="E_CANCELLED"&&token->commits()==0,"cancel after nested success rejected publication");
    expect(observed(s,"a")==std::pair<uint64_t,int64_t>{0,1}&&observed(s,"b")==std::pair<uint64_t,int64_t>{0,2},"cancel no partial writes");
    trap([&]{s.transaction([&](CellView& tx){tx.write("a",n(22));s.transaction([](CellView& v){v.write("b",n(33));return n(1);});std::this_thread::sleep_for(15ms);return n(1);},{},4096,2ms);},"E_TIMEOUT");
    expect(observed(s,"a")==std::pair<uint64_t,int64_t>{0,1}&&observed(s,"b")==std::pair<uint64_t,int64_t>{0,2},"deadline no partial writes");
    trap([&]{s.transaction([](CellView&){return n(1);},{},4096,-1ms);},"E_INPUT");
    trap([&]{s.transaction([](CellView&){return n(1);},{},4096,0ms);},"E_TIMEOUT");
}
void parallel_savepoints(){
    CellStore s;s.create("counter",n(0));s.create("never",n(10));ThreadGroup group(8,2048);constexpr int count=1000;
    for(int i=0;i<count;++i)group.submit([&](TaskContext& context){
        auto result=s.transaction([&](CellView& tx){
            auto base=tx.read("counter").as_i64();
            s.transaction([&](CellView& inner){inner.write("counter",n(base+1));return Value();});
            try{s.transaction([](CellView& inner)->Value{inner.write("never",n(99));throw std::runtime_error("rollback");});}catch(const std::runtime_error&){}
            return n(base+1);
        },context.shared_token);
        return result.json();
    });
    group.seal();auto rows=group.join(10s);std::set<uint64_t> versions;std::set<std::thread::id> threads;size_t retries=0;
    for(auto& row:rows){expect(row.status=="returned"&&row.commits==1,"actual OS thread transaction");versions.insert(uint64_t(row.value.at("writes").at("counter").as_int()));threads.insert(row.thread);retries+=row.value.at("attempts").as_int()-1;}
    expect(rows.size()==count&&versions.size()==count&&*versions.begin()==1&&*versions.rbegin()==count,"every actual commit version accounted");
    expect(observed(s,"counter")==std::pair<uint64_t,int64_t>{count,count}&&observed(s,"never")==std::pair<uint64_t,int64_t>{0,10},"parallel savepoints exact final state");
    expect(threads.size()>1&&group.peak_active()>1,"actual parallel workers");
    // Same independent lost-update negative control as the frozen test,
    // with a mutex-protected read and later write, not a C++ data race.
    std::atomic<int> unsafe{0};std::barrier both(2);
    auto bad=[&]{int old=unsafe.load();both.arrive_and_wait();unsafe.store(old+1);};
    std::thread a(bad),b(bad);a.join();b.join();expect(unsafe==1,"negative control lost update");
    std::cout<<"parallel_nested="<<count<<" OS_threads="<<threads.size()<<" retries="<<retries<<" negative_counter="<<unsafe.load()<<"\n";
}
void timed_join(){
    {ThreadGroup group(2);trap([&]{group.join(-1ms);},"E_INPUT");trap([&]{group.join(0ms);},"E_TIMEOUT");
     auto lease=group.reserve_producer();group.seal();
     trap([&]{group.join(20ms);},"E_TIMEOUT");
     trap([&]{group.submit([](TaskContext&){return Json(1);});},"E_GROUP_CLOSED");
     auto id=lease.submit([](TaskContext&){return Json(9);});
     trap([&]{group.join(20ms);},"E_TIMEOUT");lease.close();
     auto result=group.join(5s);expect(result.size()==1&&result[0].id==id&&result[0].value==Json(9),"late reserved producer task");
     auto again=group.join(0ms);expect(again.size()==1&&again[0].id==id,"repeated completed join");
     trap([&]{lease.submit([](TaskContext&){return Json();});},"E_GROUP_CLOSED");
     trap([&]{group.reserve_producer();},"E_GROUP_CLOSED");}
    {ThreadGroup group(2);std::latch reached(1),go(1);
     auto parent=group.submit([&](TaskContext& c){reached.count_down();go.wait();c.spawn([](TaskContext&){return Json(7);});return Json(5);});
     reached.wait();group.seal();auto timeout=rejection([&]{group.join(20ms);});go.count_down();auto rows=group.join(5s);
     expect(timeout=="E_TIMEOUT"&&rows.size()==2&&rows[0].id==parent&&rows[0].value==Json(5)&&rows[1].value==Json(7),"timed join preserves running producer and child");}
    {ThreadGroup group(2);std::latch reached(1),go(1);auto slow=group.submit([&](TaskContext& c){reached.count_down();go.wait();c.token.check();return Json(1);});
     reached.wait();auto bad=group.submit([](TaskContext&)->Json{throw std::runtime_error("expected failure");});auto good=group.submit([](TaskContext&){return Json(9);});
     group.seal();group.cancel(slow,"timed_out");auto timeout=rejection([&]{group.join(20ms);});go.count_down();auto rows=group.join(5s);
     expect(timeout=="E_TIMEOUT"&&rows.size()==3&&rows[0].id==slow&&rows[0].status=="timed_out"&&rows[1].id==bad&&rows[1].status=="error"&&rows[2].id==good&&rows[2].value==Json(9),"partial failure + actual cooperative timeout");}
    {ThreadGroup group(1);group.submit([&](TaskContext&){return Json(rejection([&]{group.join(1ms);}));});group.seal();
     auto rows=group.join(1s);expect(rows.size()==1&&rows[0].value==Json("E_REENTRY"),"self-join must not deadlock");}
    // No-commit noncooperative work returns after cancellation. Terminal
    // admission must not mislabel it as success. Committed work wins.
    {ThreadGroup group(1);std::latch reached(1),go(1);
     auto id=group.submit([&](TaskContext&){reached.count_down();go.wait();return Json(7);});reached.wait();group.seal();group.cancel(id);
     auto timeout=rejection([&]{group.join(20ms);});go.count_down();auto rows=group.join(2s);
     expect(timeout=="E_TIMEOUT"&&rows[0].status=="cancelled"&&rows[0].value.is_null(),"uncooperative task not force killed or false success");}
    {ThreadGroup group(1);CellStore s;s.create("a",n(0));std::latch committed(1),go(1);
     auto id=group.submit([&](TaskContext& c){s.transaction([](CellView& v){v.write("a",n(1));return Value();},c.shared_token);committed.count_down();go.wait();return Json(7);});
     committed.wait();group.seal();group.cancel(id);auto timeout=rejection([&]{group.join(20ms);});go.count_down();auto rows=group.join(2s);
     expect(timeout=="E_TIMEOUT"&&rows[0].status=="returned"&&rows[0].commits==1&&read(s,"a")==1,"actual commit won cancellation race");}
    // Deadline-vs-completion and producer-close-vs-registration races:
    // accepted registration must always be present in final sealed join.
    for(int i=0;i<100;++i){
        ThreadGroup group(1);auto lease=group.reserve_producer();group.seal();std::barrier race(2);bool admitted=false;
        std::thread producer([&]{race.arrive_and_wait();try{lease.submit([](TaskContext&){return Json(1);});admitted=true;}catch(const Error& e){if(e.code!="E_GROUP_CLOSED")std::terminate();}});
        race.arrive_and_wait();lease.close();auto timeout=rejection([&]{group.join(0ms);});producer.join();auto rows=group.join(2s);
        expect(rows.size()==size_t(admitted),"close/registration linearization");
        expect(timeout=="E_TIMEOUT"||timeout=="unexpected success","boundary result either full or timeout");
    }
    std::cout<<"join_boundary_races=100\n";
}
}
int main(){try{original_nested();nested_conflict();cancellation_and_deadline();parallel_savepoints();timed_join();std::cout<<"NESTED_JOIN_PASS assertions="<<assertions<<"\n";return 0;}catch(const std::exception& e){std::cerr<<"FAIL: "<<e.what()<<"\n";return 1;}}
