#pragma once
#include "value_ops.hpp"
#include <algorithm>
#include <optional>
#include <memory>

namespace bind {
class VM;
namespace sched {class Scheduler;}
// Diagnostics only. Every omitted detail is explicit; outlines are never
// inputs or proof of equality of an omitted subvalue.
struct TraceOutlineBudget {size_t nodes=48,bytes=2048;};
inline std::pair<Json,bool> trace_outline(const Value& value,TraceOutlineBudget& b,unsigned depth=0){
    using K=ValueKind;
    if(!b.nodes)return {Json::Object{{"omitted",true}},false};
    --b.nodes;
    switch(value.kind()){
    case K::Unit:return {Json::Object{{"kind","unit"},{"value",nullptr}},true};
    case K::I64:return {Json::Object{{"kind","i64"},{"value",value.as_i64()}},true};
    case K::Bool:return {Json::Object{{"kind","bool"},{"value",value.as_bool()}},true};
    case K::Float:return {Json::Object{{"kind","float"},{"value",inspect_float(value)}},true};
    case K::FixedInt:return {Json::Object{{"kind","fixed_int"},{"value",inspect_integer(value)}},true};
    case K::Text:{
        const auto& x=value.as_text();if(x.size()>128||x.size()>b.bytes)return {Json::Object{{"kind","text"},{"bytes",int64_t(x.size())},{"omitted",true}},false};
        b.bytes-=x.size();return {Json::Object{{"kind","text"},{"value",x}},true};
    }
    case K::Sum:{
        // Trace does not transport the complete type witness. It is a
        // diagnostic selected arm only, never a complete value proof.
        const auto& name=value.sum_case();
        if(name.size()>128||name.size()>b.bytes||depth>=3)return {Json::Object{{"kind","sum"},{"omitted",true}},false};
        b.bytes-=name.size();auto [payload,c]=trace_outline(value.sum_payload(),b,depth+1);
        return {Json::Object{{"kind","sum"},{"case",name},{"payload",std::move(payload)},
                             {"payload_complete",c},{"witness_omitted",true}},false};
    }
    case K::Map:{
        const auto& xs=value.as_map();Json::Object prefix;
        // Bounded inspection only: the complete invariant witness is not
        // serialized. Even a small fully retained map is not a typed proof.
        if(depth<2)for(const auto& [k,v]:xs){
            if(prefix.size()>=2||!b.nodes)break;
            if(k.size()>128||k.size()>b.bytes)break;
            b.bytes-=k.size();auto [outline,ignored]=trace_outline(v,b,depth+1);
            (void)ignored;prefix.emplace(k,std::move(outline));
        }
        return {Json::Object{{"kind","map"},{"entry_count",int64_t(xs.size())},
                            {"entries_prefix",std::move(prefix)},{"witness_omitted",true},{"complete",false}},false};
    }
    case K::Ref:return {Json::Object{{"kind","ref"},{"value",inspect_value(value)},{"inspection_only",true}},false};
    case K::List:{
        const auto& xs=value.as_list();Json::Array prefix;bool complete=xs.empty();
        if(depth<2){
            complete=xs.size()<=2;
            for(size_t k=0;k<std::min<size_t>(2,xs.size());++k){if(!b.nodes){complete=false;break;}auto [v,c]=trace_outline(xs[k],b,depth+1);prefix.emplace_back(std::move(v));complete=complete&&c;}
        }
        return {Json::Object{{"kind","list"},{"length",int64_t(xs.size())},{"prefix",std::move(prefix)},{"complete",complete}},complete};
    }
    case K::Record:{
        const auto& xs=value.as_record();Json::Object fields;bool complete=xs.empty();
        if(depth<3){complete=xs.size()<=8;
            for(const auto& [k,x]:xs){
                if(fields.size()>=8||!b.nodes){complete=false;break;}
                if(k.size()>128||k.size()>b.bytes){complete=false;continue;}
                b.bytes-=k.size();auto [v,c]=trace_outline(x,b,depth+1);fields.emplace(k,std::move(v));complete=complete&&c;
            }
        }
        return {Json::Object{{"kind","record"},{"field_count",int64_t(xs.size())},{"fields",std::move(fields)},{"complete",complete}},complete};
    }
    }
    return {Json::Object{{"omitted",true}},false};
}
inline Json trace_value(const Value& value){TraceOutlineBudget budget;return trace_outline(value,budget).first;}
inline Json trace_values(const std::vector<Value>& values){
    TraceOutlineBudget budget;Json::Array out;bool complete=values.size()<=8;
    for(size_t i=0;i<std::min<size_t>(values.size(),8);++i){if(!budget.nodes){complete=false;break;}auto [v,c]=trace_outline(values[i],budget);complete=complete&&c;out.emplace_back(std::move(v));}
    return Json::Object{{"count",int64_t(values.size())},{"prefix",std::move(out)},{"complete",complete}};
}

// One opt-in recorder for one exact immutable checked Program and runtime
// revision. Shared by Scheduler VMs on its one dispatch thread. The
// exact verified native plan attaches explicitly using the same actual
// operation recorder; parallel/live/replay are not silently traced.
class RuntimeTrace {
    struct Counts {uint64_t yes=0,no=0;};
    std::shared_ptr<const Program> program_;
    uint64_t revision_;
    size_t limit_;
    static constexpr size_t max_sites_=65536;
    std::optional<int64_t> virtual_time_;
    Json::Array rows_;
    std::map<std::pair<uint32_t,uint32_t>,Counts> coverage_;
    uint64_t total_=0,omitted_=0,failed_=0,mismatched_=0,coverage_dropped_=0;
    // A recorder has one execution provenance for its entire lifetime.
    // Only actual VM/Scheduler attachment sets it; it isn't supplied by
    // source, wire, CLI, or a public diagnostic stamping method.
    enum class Execution : uint8_t { Unattached, Interpreted, Native };
    Execution execution_=Execution::Unattached;
    friend class VM;
    friend class sched::Scheduler;
    void bind_execution(bool native){
        const auto wanted=native?Execution::Native:Execution::Interpreted;
        if(execution_==Execution::Unattached){
            if(total_!=0)throw Error("E_TARGET_UNSUPPORTED","cannot attach a recorder containing unbound observations");
            execution_=wanted;
        }else if(execution_!=wanted)
            throw Error("E_TARGET_UNSUPPORTED","trace collector execution mode cannot change");
    }
    bool same(const Program* p,uint64_t revision) noexcept {return p==program_.get()&&revision==revision_;}
public:
    explicit RuntimeTrace(std::shared_ptr<const Program> p,uint64_t revision,size_t max_rows)
        :program_(std::move(p)),revision_(revision),limit_(max_rows){
        if(!program_||revision==0||revision>uint64_t(INT64_MAX)||max_rows==0||max_rows>16384)throw Error("E_INPUT","trace requires one exact program/revision and 1..16384 rows");
        rows_.reserve(std::min<size_t>(max_rows,256));
    }
    bool belongs_to(const Program* p,uint64_t revision)const noexcept{return p==program_.get()&&revision==revision_;}
    void time(std::optional<int64_t> t) noexcept{virtual_time_=t;}
    // All fallible projection/diagnostic allocations occur INSIDE the
    // recorder's no-throw region. Trace loss does not change execution.
    template<class Fill> void event(std::string_view kind,Fill&& fill) noexcept{
        ++total_;
        if(rows_.size()>=limit_){++omitted_;return;}
        try{
            Json::Object row{{"seq",int64_t(total_)},{"kind",std::string(kind)},
                {"virtual_time",virtual_time_?Json(*virtual_time_):Json(nullptr)}};
            fill(row);rows_.emplace_back(std::move(row));
        }catch(...){++omitted_;++failed_;}
    }
    template<class Fill> void program_event(const Program* p,uint64_t revision,std::string_view kind,Fill&& fill) noexcept{
        if(!same(p,revision)){++total_;++omitted_;++mismatched_;return;}
        event(kind,[&](Json::Object& row){row.emplace("program_revision",int64_t(revision));fill(row);});
    }
    void branch(const Program* p,uint64_t revision,uint32_t def,uint32_t pc,uint64_t root,uint64_t context,
                uint64_t step,bool condition,uint32_t successor) noexcept{
        if(!same(p,revision)){++total_;++omitted_;++mismatched_;++coverage_dropped_;return;}
        try{
            auto key=std::make_pair(def,pc);auto it=coverage_.find(key);
            if(it==coverage_.end()){
                if(coverage_.size()>=max_sites_)++coverage_dropped_;
                else it=coverage_.emplace(key,Counts{}).first;
            }
            if(it!=coverage_.end())(condition?it->second.yes:it->second.no)++;
        }catch(...){++coverage_dropped_;}
        program_event(p,revision,"branch",[&](Json::Object& row){
            const auto& f=p->functions.at(def);const auto& ins=f.code.at(pc);
            row.emplace("definition",f.id);row.emplace("pc",int64_t(pc));row.emplace("path",ins.path);
            row.emplace("root_context",int64_t(root));row.emplace("context",int64_t(context));row.emplace("step",int64_t(step));
            row.emplace("condition",condition);row.emplace("successor_pc",int64_t(successor));
        });
    }
    Json report() const{
        Json::Array branches;uint64_t sites=0,site_omitted=0,observed=0,both=0;
        for(uint32_t id=0;id<program_->functions.size();++id){
            const auto& f=program_->functions[id];
            for(uint32_t pc=0;pc<f.code.size();++pc){
                const auto& ins=f.code[pc];if(ins.op!=Op::JumpFalse)continue;++sites;
                auto it=coverage_.find({id,pc});uint64_t yes=0,no=0;
                if(it!=coverage_.end()){yes=it->second.yes;no=it->second.no;}
                if(yes||no)++observed;
                if(yes&&no)++both;
                if(branches.size()>=max_sites_){++site_omitted;continue;}
                branches.emplace_back(Json::Object{{"definition",f.id},{"pc",int64_t(pc)},{"path",ins.path},
                    {"true_successor_pc",int64_t(pc)+1},{"false_successor_pc",int64_t(ins.a)},
                    {"true_count",int64_t(yes)},{"false_count",int64_t(no)},
                    {"status",yes?(no?"observed_both":"observed_true_only"):(no?"observed_false_only":"not_observed")}});
            }
        }
        Json::Object report{{"schema","bind.actual-flow-trace-v1"},{"scope",execution_==Execution::Native?"native_actual_shared_gate_dispatch":"interpreted_actual_dispatch"},
            {"program_revision",int64_t(revision_)},{"event_limit",int64_t(limit_)},{"total_events",int64_t(total_)},
            {"omitted_events",int64_t(omitted_)},{"projection_failures",int64_t(failed_)},{"program_identity_mismatches",int64_t(mismatched_)},
            {"event_stream_complete",omitted_==0},{"coverage_complete",coverage_dropped_==0&&mismatched_==0&&site_omitted==0},
            {"coverage_dropped",int64_t(coverage_dropped_)},{"branch_sites",int64_t(sites)},{"branch_sites_omitted",int64_t(site_omitted)},
            {"observed_sites",int64_t(observed)},{"both_outcomes_sites",int64_t(both)},{"branches",std::move(branches)},{"events",rows_}};
        if(program_->extended_sum||program_->extended_collections)
            report.emplace("typed_decision_profile","retained_match_attempt_events_v1");
        return report;
    }
};
} // namespace bind
