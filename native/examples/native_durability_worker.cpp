// Native process entry point for the generic durable graph runtime plus a
// local independent synthetic payment provider. No Python subprocess.
#include "durability.hpp"
#include "native_payment_provider.hpp"
#include "versions.hpp"
#include <chrono>
#include <csignal>
#include <fstream>
#include <filesystem>
#include <iostream>
#include <sstream>
#include <thread>
#include <unistd.h>

using namespace bind;
using namespace bind::durable;
using namespace bind::sample;
using J=Json;using A=J::Array;using O=J::Object;
namespace{
const J nil;
const J& get(const J& x,std::string_view key,const J& fallback=nil){return x.contains(key)?x.at(key):fallback;}
void need(bool b,std::string m){if(!b)throw Error("E_INPUT",std::move(m));}
std::string text(const J& x){need(x.is_text(),"expected text");return x.as_text();}
int64_t num(const J& x){need(x.is_int(),"expected integer");return x.as_int();}
bool boolean(const J& x){need(x.is_bool(),"expected bool");return x.as_bool();}
J load(std::string path){std::ifstream f(path);need(bool(f),"cannot open input "+path);std::ostringstream s;s<<f.rdbuf();return parse(s.str());}
J graph_of(const J& cmd){return cmd.contains("graph")?cmd.at("graph"):load(text(cmd.at("graph_file")));}
std::optional<std::string> optional_text(const J& x){return x.is_null()?std::optional<std::string>{}:std::optional<std::string>{text(x)};}
std::optional<int64_t> optional_int(const J& x){return x.is_null()?std::optional<int64_t>{}:std::optional<int64_t>{num(x)};}
struct Runner {
    std::shared_ptr<PaymentProvider> provider;
    DurableRuntime rt;
    std::unique_ptr<VersionStore> store;
    Runner(std::string journal,std::string service,bool dedup,Fault f,uint64_t budget):provider(std::make_shared<PaymentProvider>(service,dedup)),rt(journal,provider,std::move(f),budget){}
    J execute(const J& c){
        auto op=text(c.at("op"));
        if(op=="plan"){provider->plan(text(c.at("key")),c.at("entries").as_array(),get(c,"override_receipt",J(O{})),get(c,"stuck",J(A{})).as_array(),get(c,"isolated",J(A{})).as_array());return J();}
        if(op=="publish")return rt.publish(graph_of(c));
        if(op=="publish_snapshot")return rt.publish_snapshot(c.at("snapshot"));
        if(op=="store_create"){store=std::make_unique<VersionStore>(graph_of(c));return J(int64_t(store->current()));}
        if(op=="store_bind"){need(bool(store),"store not initialized");auto rev=store->bind(c.at("path").as_array(),c.at("value"),optional_int(get(c,"expected")).has_value()?std::optional<uint64_t>{uint64_t(num(c.at("expected")))}:std::optional<uint64_t>{});return J(int64_t(rev));}
        if(op=="store_publish"){need(bool(store),"store not initialized");return rt.publish_snapshot(store->export_snapshot());}
        if(op=="store_collect"){need(bool(store),"store not initialized");auto x=store->collect();A removed;for(auto rev:x.removed)removed.emplace_back(int64_t(rev));return O{{"removed",removed},{"live",int64_t(x.live)},{"head",int64_t(x.head)}};}
        if(op=="start")return rt.start(text(c.at("root")),c.at("state"),optional_text(get(c,"version")),text(get(c,"event",J("start"))),get(c,"payload"),num(get(c,"priority",J(0))));
        if(op=="post")return rt.post(text(c.at("root")),text(c.at("kind")),get(c,"payload"),optional_int(get(c,"at")),num(get(c,"priority",J(1))),optional_text(get(c,"event_id")),get(c,"context",J("root")));
        if(op=="run")return J(int64_t(rt.run_until(num(c.at("until")))));
        if(op=="resume"){rt.resume_at(num(c.at("when")));return J();}
        if(op=="report")return rt.report(text(c.at("root")));
        if(op=="provider")return provider->report();
        if(op=="versions")return rt.versions();
        if(op=="collect_versions")return rt.collect_versions();
        if(op=="now")return J(rt.now());
        if(op=="replay"){
            std::string id;if(c.contains("delivery_id"))id=text(c.at("delivery_id"));else{auto rows=provider->receipts();need(rows.size()==1,"delivery ID required");id=text(rows[0].at("id"));}
            provider->replay_delivery(id);return J();
        }
        if(op=="child_status"){
            std::string id;if(c.contains("intent"))id=text(c.at("intent"));else{
                auto root=text(c.at("root"));auto ctx=c.at("context");for(auto& l:rt.leases(root))if(l.at("ctx")==ctx)id=text(l.at("intent"));need(!id.empty(),"lease not found");}
            return provider->child_status(id);
        }
        throw Error("E_INPUT","unknown worker operation "+op);
    }
    J apply(const J& commands){need(commands.is_array(),"commands must be array");A results;
        for(auto& c:commands.as_array()){
            auto error=get(c,"expect_error");
            try{auto r=execute(c);if(!error.is_null())throw Error("E_ORACLE","expected rejection: "+text(error));results.push_back(std::move(r));}
            catch(const Error& e){if(error.is_null()||e.code=="E_ORACLE"||std::string(e.what()).find(text(error))==std::string::npos)throw;results.emplace_back(O{{"rejected",true},{"code",e.code},{"message",e.what()}});}
        }return results;
    }
};
}
int main(int argc,char** argv){
    try{
        std::string journal=":memory:",service=":memory:",fault,script;
        bool dedup=true,kill_after=false;int64_t hold=0;uint64_t budget=100000;std::optional<int64_t> until,resume;
        for(int i=1;i<argc;++i){std::string arg=argv[i];if(arg=="--kill-after"){kill_after=true;continue;}if(arg=="--no-dedup"){dedup=false;continue;}need(i+1<argc,"missing option value");std::string value=argv[++i];
            if(arg=="--journal")journal=value;else if(arg=="--service")service=value;else if(arg=="--fault")fault=value;else if(arg=="--script")script=value;
            else if(arg=="--budget"){auto n=std::stoll(value);need(n>0,"invalid activation budget");budget=uint64_t(n);}else if(arg=="--until")until=std::stoll(value);else if(arg=="--resume-at")resume=std::stoll(value);else if(arg=="--hold-ms")hold=std::stoll(value);else throw Error("E_INPUT","unknown worker option "+arg);}
        need(hold>=0&&hold<=60000,"invalid lock hold time");
        if(journal!=":memory:"&&service!=":memory:"){std::error_code ec;bool same=std::filesystem::equivalent(journal,service,ec);need(!same&&std::filesystem::weakly_canonical(journal)!=std::filesystem::weakly_canonical(service),"journal and provider must be independent files");}
        Runner runner(journal,service,dedup,[&](std::string_view point){if(point==fault)::_exit(71);},budget);
        if(hold){std::cerr<<"writer-ready\n"<<std::flush;std::this_thread::sleep_for(std::chrono::milliseconds(hold));}
        A results;
        if(!script.empty()){auto job=load(script);results=runner.apply(job.is_array()?job:job.at("commands")).as_array();}
        else if(!until&&!hold){std::ostringstream in;in<<std::cin.rdbuf();auto job=parse(in.str());results=runner.apply(job.is_array()?job:job.at("commands")).as_array();}
        if(resume)runner.rt.resume_at(*resume);
        if(until)results.emplace_back(int64_t(runner.rt.run_until(*until)));
        if(kill_after){::kill(::getpid(),SIGKILL);::_exit(72);}
        std::cout<<dump(O{{"ok",true},{"results",results},{"now",runner.rt.now()}})<<"\n";
        return 0;
    }catch(const Error& e){std::cerr<<dump(O{{"ok",false},{"code",e.code},{"message",e.what()}})<<"\n";return 1;}
    catch(const std::exception& e){std::cerr<<dump(O{{"ok",false},{"code","E_RUNTIME"},{"message",e.what()}})<<"\n";return 1;}
}
