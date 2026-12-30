#pragma once
#include "heap.hpp"
#include <algorithm>
#include <limits>
#include <functional>

namespace bind {
inline constexpr size_t managed_heap_default_objects=2000000;
inline bool managed_gc_eligible(const Program& p){
    return p.imports.empty()&&std::none_of(p.functions.begin(),p.functions.end(),
        [](const Function& f){return bool(f.effect_mask&EffectForeign);});
}
// Common bounded root enumeration. This is not a new language Value.
class GcRoots {
    size_t remaining_;
public:
    std::vector<Value> values;
    explicit GcRoots(size_t limit=std::numeric_limits<size_t>::max()):remaining_(limit){}
    size_t remaining()const noexcept{return remaining_;}
    void check(size_t n)const{if(n>remaining())throw HeapError("E_RESOURCE","managed GC root budget exhausted");}
    void visit(size_t n=1){check(n);remaining_-=n;}
    void push_back(const Value& v){visit();values.push_back(v);}
    void append(const std::vector<Value>& xs){visit(xs.size());values.insert(values.end(),xs.begin(),xs.end());}
    std::vector<Value> take(){return std::move(values);}
};
class ManagedGc {
    Heap& heap_;
    const size_t threshold_,interval_;
    const uint64_t work_limit_;
    uint64_t last_collection_allocated_=0,sweeps_=0,reclaimed_=0,work_=0,deferred_=0;
    size_t peak_=0;
public:
    explicit ManagedGc(Heap& heap):heap_(heap),
        threshold_(std::max(size_t(1),heap.pressure().limit-heap.pressure().limit/4)),
        interval_(std::max(size_t(1),heap.pressure().limit/4)),
        work_limit_(std::max(uint64_t(4096),std::min(uint64_t(8000000),uint64_t(heap.pressure().limit)*64u))){}
    // Called only by actual shared allocating operations, after validate
    // ordinary effect restrictions and before first allocation/mutation.
    // A pressure decision needs no graph scan on normal allocations.
    template<class Deferred,class Roots>void before_allocation(size_t upper_bound,Deferred&& defer,Roots&& roots){
        if(!upper_bound)return;
        const auto p=heap_.pressure();peak_=std::max(peak_,p.live);
        const bool capacity=upper_bound>p.limit-p.live;
        const bool periodic=p.live>=threshold_&&p.allocated-last_collection_allocated_>=interval_;
        if(!capacity&&!periodic)return;
        if(defer(size_t(work_limit_))){
            ++deferred_;
            if(capacity)throw HeapError("E_RESOURCE","heap object budget exhausted");
            return;
        }
        // Root enumeration has its own bounded cardinality. The complete
        // collector charges every traversed root/node/edge and sweep row.
        auto all=roots(size_t(work_limit_));
        auto actual=heap_.collect_managed(all,work_limit_);
        last_collection_allocated_=p.allocated;++sweeps_;reclaimed_+=actual.sweep.reclaimed;work_+=actual.work;
        if(upper_bound>p.limit-actual.sweep.live)throw HeapError("E_RESOURCE","heap object budget exhausted");
    }
    Json report(bool exposed=false)const{
        const auto p=heap_.pressure();
        return Json::Object{{"policy","owned_managed_pressure_gc_v1"},{"live",int64_t(p.live)},{"limit",int64_t(p.limit)},
            {"allocated",int64_t(p.allocated)},{"reclaimed",int64_t(reclaimed_)},{"sweeps",int64_t(sweeps_)},
            {"peak_live_observed",int64_t(std::max(peak_,p.live))},{"collection_work",int64_t(work_)},
            {"per_collection_work_limit",int64_t(work_limit_)},{"deferred_pressure_sites",int64_t(deferred_)},
            {"external_heap_exposure_disables_auto",exposed}};
    }
};
}
