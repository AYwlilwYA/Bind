#include "heap.hpp"
#include <atomic>
#include <limits>
#include <unordered_set>

namespace bind {

namespace {
std::atomic<std::uint64_t> heap_sequence{1};
std::uint64_t next_heap_id() {
    // Never silently wrap identities and alias a live or stale heap handle.
    auto value=heap_sequence.load(std::memory_order_relaxed);
    for (;;) {
        if (value==std::numeric_limits<std::uint64_t>::max())
            throw HeapError("E_RESOURCE","heap identity exhausted");
        if (heap_sequence.compare_exchange_weak(value,value+1,std::memory_order_relaxed))
            return value;
    }
}
}

Heap::Heap(std::size_t max_objects):identity_(next_heap_id()),max_objects_(max_objects) {
    if (!max_objects_) throw HeapError("E_RESOURCE","positive heap object limit required");
}
Heap::~Heap() noexcept {
    // At host teardown no language roots survive. Explicit resource cleanup
    // is attempted once even if the user doesn't perform a final collection.
    // Cleanup at destruction is not external success confirmation.
    for (auto& [id,cell] : cells_) cleanup_cell(cell,nullptr);
}

Heap::Cell& Heap::require(Ref ref) {
    if (ref.heap!=identity_) throw HeapError("E_HEAP","foreign heap reference");
    auto it=cells_.find(ref.id);
    if (it==cells_.end()) throw HeapError("E_HEAP","stale heap reference");
    return it->second;
}
const Heap::Cell& Heap::require(Ref ref) const {
    if (ref.heap!=identity_) throw HeapError("E_HEAP","foreign heap reference");
    auto it=cells_.find(ref.id);
    if (it==cells_.end()) throw HeapError("E_HEAP","stale heap reference");
    return it->second;
}

struct Heap::WorkBudget {
    uint64_t remaining;
    void charge(size_t n){
        if(n>remaining)throw HeapError("E_RESOURCE","managed GC work budget exhausted before sweep");
        remaining-=n;
    }
};
std::vector<Ref> Heap::references(const Value& value,WorkBudget* work) {
    std::vector<const Value*> pending{&value};
    std::unordered_set<const void*> seen;
    std::vector<Ref> result;
    // Ref identity includes heap; use simple pair hash for edge dedup.
    struct RefHash {
        std::size_t operator()(Ref r) const noexcept {
            return std::hash<std::uint64_t>{}(r.heap) ^
                (std::hash<std::uint64_t>{}(r.id)+0x9e3779b97f4a7c15ULL);
        }
    };
    std::unordered_set<Ref,RefHash> refs;
    while(!pending.empty()) {
        if(work)work->charge(1);
        auto* v=pending.back();pending.pop_back();
        if(v->kind()==ValueKind::Ref) {
            auto r=v->as_ref();
            if(refs.insert(r).second)result.push_back(r);
        } else if(v->kind()==ValueKind::List) {
            if(seen.insert(v->container_identity()).second){
                if(work)work->charge(v->as_list().size());
                for(const auto& child:v->as_list())pending.push_back(&child);
            }
        } else if(v->kind()==ValueKind::Sum) {
            if(seen.insert(v->container_identity()).second){if(work)work->charge(1);pending.push_back(&v->sum_payload());}
        } else if(v->kind()==ValueKind::Record||v->kind()==ValueKind::Map) {
            if(seen.insert(v->container_identity()).second){
                auto collect=[&](const auto& values){
                    if(work)work->charge(values.size());
                    for(const auto& [key,child]:values)pending.push_back(&child);
                };
                if(v->kind()==ValueKind::Map)collect(v->as_map());else collect(v->as_record());
            }
        }
    }
    return result;
}
void Heap::validate_refs(const std::vector<Ref>& refs) const {
    for(auto ref:refs) (void)require(ref);
}
Ref Heap::insert(Cell cell) {
    // Caller holds lock_ and checked outgoing edges.
    if(cells_.size()>=max_objects_ || next_id_==std::numeric_limits<std::uint64_t>::max())
        throw HeapError("E_RESOURCE","heap object budget exhausted");
    auto id=next_id_;
    cells_.emplace(id,std::move(cell));
    ++next_id_;++allocated_;
    return Ref{identity_,id};
}
Ref Heap::allocate(std::string kind,Value value) {
    if(kind.empty()||kind=="closure"||kind=="resource"||kind.rfind("resource:",0)==0)
        throw HeapError("E_HEAP","invalid data object kind");
    auto refs=references(value);
    std::lock_guard guard(lock_);
    validate_refs(refs);
    return insert(Cell{std::move(kind),std::move(value),std::nullopt,std::move(refs),{}});
}
Ref Heap::allocate_closure(ClosureData closure) {
    if(!closure.program) throw HeapError("E_HEAP","closure must pin its checked program");
    std::vector<Ref> refs;
    for(auto [slot,ref]:closure.captures) refs.push_back(ref);
    std::lock_guard guard(lock_);
    validate_refs(refs);
    return insert(Cell{"closure",{},std::move(closure),std::move(refs),{}});
}
Ref Heap::allocate_resource(Value token,std::function<void(Value)> cleanup) {
    if(!cleanup)throw HeapError("E_HEAP","resource cleanup required");
    auto refs=references(token);
    std::lock_guard guard(lock_);
    validate_refs(refs);
    return insert(Cell{"resource",std::move(token),std::nullopt,std::move(refs),std::move(cleanup)});
}
Ref Heap::allocate_typed_resource(std::string resource_id,Value token,std::function<void(Value)> cleanup) {
    if(resource_id.empty()||resource_id.size()>256||!cleanup)throw HeapError("E_HEAP","typed resource identity and cleanup required");
    auto refs=references(token);
    std::lock_guard guard(lock_);
    validate_refs(refs);
    return insert(Cell{"resource:"+resource_id,std::move(token),std::nullopt,std::move(refs),std::move(cleanup)});
}
Value Heap::get(Ref ref) const {
    std::lock_guard guard(lock_);
    const auto& cell=require(ref);
    if(cell.closure)throw HeapError("E_TYPE","a closure is not readable as a data cell");
    return cell.value; // shared const containers; overwrite replaces entire snapshot
}
void Heap::write(Ref ref,Value value) {
    auto refs=references(value);
    std::lock_guard guard(lock_);
    auto& cell=require(ref);
    if(cell.closure||cell.cleanup)throw HeapError("E_TYPE","cannot write closure/resource as data");
    validate_refs(refs);
    cell.value=std::move(value);
    cell.data_refs=std::move(refs);
}
std::string Heap::kind(Ref ref) const {
    std::lock_guard guard(lock_);
    return require(ref).kind;
}
std::string Heap::resource_type(Ref ref) const {
    std::lock_guard guard(lock_);
    const auto& cell=require(ref);
    if(!cell.cleanup||cell.kind.rfind("resource:",0)!=0)throw HeapError("E_TYPE","expected typed native resource");
    return cell.kind.substr(9);
}
ClosureData Heap::closure(Ref ref) const {
    std::lock_guard guard(lock_);
    const auto& cell=require(ref);
    if(!cell.closure)throw HeapError("E_TYPE","expected closure");
    return *cell.closure;
}
bool Heap::alive(Ref ref) const {
    std::lock_guard guard(lock_);
    return ref.heap==identity_ && cells_.contains(ref.id);
}
std::size_t Heap::live() const {
    std::lock_guard guard(lock_);
    return cells_.size();
}
std::uint64_t Heap::allocated() const {
    std::lock_guard guard(lock_);
    return allocated_;
}
std::uint64_t Heap::reclaimed() const {
    std::lock_guard guard(lock_);
    return reclaimed_;
}

void Heap::cleanup_cell(Cell& cell,std::vector<std::string>* failures) noexcept {
    if(!cell.cleanup)return;
    auto cleanup=std::move(cell.cleanup);
    try { cleanup(cell.value); }
    catch(const std::exception& error) {
        if(failures) { try { failures->push_back(error.what()); }catch(...){} }
    }
    catch(...) {
        if(failures) { try { failures->push_back("resource cleanup raised unknown error"); }catch(...){} }
    }
}
HeapPressure Heap::pressure() const{
    std::lock_guard guard(lock_);
    return {max_objects_,cells_.size(),allocated_,reclaimed_};
}
Sweep Heap::collect(const std::vector<Value>& roots) {return collect_impl(roots,nullptr,false);}
ManagedSweep Heap::collect_managed(const std::vector<Value>& roots,uint64_t max_work){
    if(!max_work)throw HeapError("E_RESOURCE","managed GC work budget must be positive");
    WorkBudget work{max_work};
    auto result=collect_impl(roots,&work,true);
    return {std::move(result),max_work-work.remaining};
}
Sweep Heap::collect_impl(const std::vector<Value>& roots,WorkBudget* work,bool managed_only) {
    // Root traversal and all heap edges are checked before changing table.
    // Invalid roots fail closed; no dangling pointer traversal/silent sweep.
    std::vector<Ref> pending;
    for(const auto& root:roots) {
        if(work)work->charge(1);
        auto edges=references(root,work);
        if(work)work->charge(edges.size());
        pending.insert(pending.end(),edges.begin(),edges.end());
    }
    std::vector<Cell> dead;
    Sweep result;
    {
        std::lock_guard guard(lock_);
        std::unordered_set<std::uint64_t> marked;
        // Auto mode must never release a resource or execute a finalizer.
        // Validate whole heap and charge the scan before any mutation.
        if(managed_only){
            work->charge(cells_.size());
            for(const auto& [_,cell]:cells_)
                if(cell.cleanup)throw HeapError("E_TARGET_UNSUPPORTED","managed GC excludes external resource finalizers");
        }
        while(!pending.empty()){
            if(work)work->charge(1);
            auto ref=pending.back();pending.pop_back();
            const auto& cell=require(ref);
            if(!marked.insert(ref.id).second)continue;
            if(work)work->charge(cell.data_refs.size());
            pending.insert(pending.end(),cell.data_refs.begin(),cell.data_refs.end());
        }
        // Complete marking+work validation before the first erase.
        if(work)work->charge(cells_.size());
        dead.reserve(cells_.size()-marked.size());
        for(auto it=cells_.begin();it!=cells_.end();) {
            if(marked.contains(it->first)){++it;continue;}
            dead.push_back(std::move(it->second));
            it=cells_.erase(it);
        }
        result.marked=marked.size();
        result.reclaimed=dead.size();
        result.live=cells_.size();
        reclaimed_+=dead.size();
        // The table drops unreachable rows rather than relying on C++ shared
        // pointer refcounts. Bucket shrinking is not a logical guarantee.
    }
    // Release resource tokens and closure Program pins outside the heap lock.
    for(auto& cell:dead)cleanup_cell(cell,&result.finalizer_failures);
    return result;
}
} // namespace bind
