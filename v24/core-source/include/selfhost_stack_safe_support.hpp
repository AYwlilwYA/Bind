#pragma once
/* Candidate Linux x86-64 stack-admission profile, not frozen runtime.
 * Generated native callable wrappers guard before entering the potentially
 * large machine frame. The link driver's GCC .su table is authoritative
 * for the measured generated-body stack usage.
 * A conservative helper reserve is a prototype resource policy, not a
 * universal proof of every dynamic C++ runtime callee's stack consumption.
 */
#include "selfhost_codegen_support.hpp"
#include <pthread.h>
#include <cstdint>
#include <limits>

namespace bind::selfhost_safe_stack {
extern const std::size_t measured_body_sizes[];
extern const std::size_t measured_body_count;
extern const std::size_t measured_metadata_bytes;
// Explicit conservative policy, bound by the actual trusted link table.
extern const std::size_t measured_helper_reserve_bytes;
extern const std::size_t measured_startup_bytes;
struct StackRange {
    std::uintptr_t low=0,high=0;
    StackRange(){
#if defined(__linux__) && defined(__x86_64__)
        pthread_attr_t a;
        if(pthread_getattr_np(pthread_self(),&a)!=0)
            throw Error("E_RESOURCE","cannot attest native thread stack bounds");
        void* base=nullptr;std::size_t size=0,guard=0;
        const int status=pthread_attr_getstack(&a,&base,&size);
        const int guard_status=pthread_attr_getguardsize(&a,&guard);
        pthread_attr_destroy(&a);
        const auto address=reinterpret_cast<std::uintptr_t>(base);
        if(status!=0||guard_status!=0||!base||size<=guard||address>std::numeric_limits<std::uintptr_t>::max()-size)
            throw Error("E_RESOURCE","invalid native thread stack bounds");
        low=address+guard;high=address+size;
#else
        throw Error("E_RESOURCE","unsupported native host stack layout");
#endif
    }
};
[[gnu::noinline]] inline void admit_bytes(std::size_t need){
    if(!need||measured_helper_reserve_bytes<512*1024)throw Error("E_RESOURCE","missing generated native stack profile");
    const auto reserve=measured_helper_reserve_bytes;
    static thread_local StackRange bounds;
    volatile char marker=0;
    const auto address=reinterpret_cast<std::uintptr_t>(&marker);
    // Linux SysV x86-64 stack grows downward. Do not call the large native
    // generated body if its measured frame plus helper/error reserve cannot
    // fit on the actual current thread stack. No ulimit modification.
    if(address<bounds.low||address>=bounds.high||need>address-bounds.low||
       reserve>address-bounds.low-need)
        throw Error("E_RESOURCE","native host stack reserve exceeded");
}
[[gnu::noinline]] inline void admit(std::size_t id){
    if(id>=measured_body_count)throw Error("E_RESOURCE","missing generated native stack profile");
    admit_bytes(measured_body_sizes[id]);
}
[[gnu::noinline]] inline void admit_metadata(){admit_bytes(measured_metadata_bytes);}
[[gnu::noinline]] inline bool preflight(){
    // Runs before args-file transport or generated metadata. Startup helpers
    // are measured by the same builder; leave conservative reserve.
    try{admit_bytes(measured_startup_bytes);return true;}
    catch(const Error& e){
        std::cout<<dump(Json::Object{{"ok",false},{"code",e.code},{"path","$"},{"message",std::string(e.what())},{"steps",0}})<<'\n';
        return false;
    }
}
} // namespace bind::selfhost_safe_stack
