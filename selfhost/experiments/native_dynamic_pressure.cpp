// Actual lowered native scheduler for the *unchanged* frozen Python graph.
// Input fixture is emitted verbatim by native_dynamic_pressure.py.
#include "scheduler.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <unordered_set>
#include <sys/resource.h>
using namespace bind;
using namespace bind::sched;
static void need(bool ok,const char* what){if(!ok)throw Error("E_ORACLE",what);}
int main(int argc,char** argv){
    if(argc!=4){std::cerr<<"usage: native_dynamic_pressure graph.json size waiting(0/1)\n";return 2;}
    const int64_t count=std::stoll(argv[2]);bool waiting=std::string(argv[3])=="1";
    auto start=std::chrono::steady_clock::now();
    try{
        need(count>=0&&count<=100000,"size out of range");
        std::ifstream f(argv[1]);std::stringstream buffer;buffer<<f.rdbuf();need(bool(f),"read fixture failed");
        Json source=parse(buffer.str());auto program=std::make_shared<const Program>(lower(source));
        auto translated=std::chrono::steady_clock::now();
        Scheduler scheduler(program,Limits{10'000'000,65'536});Value::List items;items.reserve(size_t(count));
        for(int64_t i=0;i<count;++i)items.push_back(Value::i64(i));
        auto root=scheduler.submit("wave",{{"items",Value::list(std::move(items))},{"grow",Value::boolean(false)}});
        Json metrics=scheduler.run();auto returned=std::chrono::steady_clock::now();
        // No graph simulation: these are actual VM return values, not a
        // reconstructed/handwritten list. No JSON dump of the massive rows.
        Value rows=scheduler.value(root);need(rows.kind()==ValueKind::List&&rows.as_list().size()==size_t(count),"row count");
        std::unordered_set<int64_t> contexts;contexts.reserve(size_t(count));
        for(int64_t i=0;i<count;++i){const auto& row=rows.as_list()[size_t(i)].as_record();
            need(row.at("status").as_text()=="returned","worker status");
            need(row.at("version").as_i64()==1,"worker version");
            need(row.at("value").as_i64()==i*2,"worker value");
            need(row.at("error").kind()==ValueKind::Unit,"worker error");
            need(row.at("reason").as_text()=="value","worker exit reason");
            need(contexts.insert(row.at("context").as_i64()).second,"duplicate worker context");
            need(row.at("time").as_i64()==(waiting?i/8+1:0),"worker virtual time");
        }
        need(metrics.at("spawns").as_int()==count,"actual spawn count");
        need(metrics.at("active").as_int()==0&&metrics.at("ready").as_int()==0&&metrics.at("scheduled").as_int()==0&&metrics.at("quiescent").as_bool(),"contexts/events unfinished");
        need(scheduler.now()==(waiting?(count+7)/8:0),"total virtual time");
        need(metrics.at("peak_group_active").as_int()==(waiting?std::min<int64_t>(count,8):std::min<int64_t>(count,1)),"peak active count");
        need(metrics.at("peak_group_pending").as_int()==(waiting?std::max<int64_t>(0,count-8):0),"peak pending count");
        size_t before=scheduler.heap().live();uint64_t allocated=scheduler.heap().allocated();
        rows=Value{};scheduler.release_result(root);auto swept=scheduler.collect();
        need(swept.live==0&&swept.finalizer_failures.empty(),"unreachable heap remains");
        auto end=std::chrono::steady_clock::now();struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
        auto us=[](auto a,auto b){return int64_t(std::chrono::duration_cast<std::chrono::microseconds>(b-a).count());};
        Json answer=Json::Object{{"passed",true},{"size",count},{"waiting",waiting},{"checked_rows",count},{"unique_task_contexts",int64_t(contexts.size())},
            {"scheduler","native_lowered_virtual"},{"execution",metrics},{"heap_before_collect",Json::Object{{"live",int64_t(before)},{"allocated",int64_t(allocated)}}},
            {"collect",Json::Object{{"live",int64_t(swept.live)},{"marked",int64_t(swept.marked)},{"reclaimed",int64_t(swept.reclaimed)}}},
            {"maxrss_kib",int64_t(usage.ru_maxrss)},{"elapsed_us",us(start,end)},{"translate_us",us(start,translated)},{"run_through_return_us",us(translated,returned)}};
        std::cout<<dump(answer)<<"\n";return 0;
    }catch(const Error& e){std::cerr<<dump(Json::Object{{"passed",false},{"size",count},{"waiting",waiting},{"code",e.code},{"message",e.what()}})<<"\n";return 1;}
    catch(const std::exception& e){std::cerr<<dump(Json::Object{{"passed",false},{"size",count},{"waiting",waiting},{"code","E_RUNTIME"},{"message",e.what()}})<<"\n";return 1;}
}
