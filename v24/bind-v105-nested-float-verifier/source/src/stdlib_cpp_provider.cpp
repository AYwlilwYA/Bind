#include "stdlib_cpp_provider.hpp"
#include <charconv>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <cstring>
#include <system_error>

namespace {
// Typed C++ implementation using the real stdlib; never guessed overloads.
std::string format_decimal(std::int64_t value){
    char buffer[32];
    auto result=std::to_chars(buffer,buffer+sizeof buffer,value);
    if(result.ec!=std::errc{})throw std::runtime_error("decimal formatting");
    return std::string(buffer,result.ptr);
}
std::string join_bytes(const char* first,size_t n,const char* second,size_t m){
    if(n>65536||m>65536-n)throw std::length_error("joined bytes exceed limit");
    std::string out;
    if(n)out.assign(first,n);
    if(m)out.append(second,m);
    return out;
}
int output(const std::string& s,BindCResult* r){
    if(s.size()>r->capacity||(!r->data&&!s.empty()))return BC_BAD_ARGUMENT;
    if(!s.empty())std::memcpy(r->data,s.data(),s.size());
    r->size=s.size();return BC_OK;
}
}
extern "C" int bind_cpp_format_adapter(const BindCArg* a,size_t n,BindCResult* r) noexcept {
    try {
        if(n!=1||a[0].kind!=BC_I64||r->kind!=BC_BYTES)return BC_BAD_ARGUMENT;
        return output(format_decimal(a[0].number),r);
    } catch(const std::bad_alloc&){return BC_RESOURCE;}catch(...){return BC_FAILED;}
}
extern "C" int bind_cpp_join_adapter(const BindCArg* a,size_t n,BindCResult* r) noexcept {
    try {
        if(n!=2||a[0].kind!=BC_BYTES||a[1].kind!=BC_BYTES||r->kind!=BC_BYTES||
           (!a[0].data&&a[0].size)||(!a[1].data&&a[1].size))return BC_BAD_ARGUMENT;
        return output(join_bytes(reinterpret_cast<const char*>(a[0].data),a[0].size,
                     reinterpret_cast<const char*>(a[1].data),a[1].size),r);
    } catch(const std::bad_alloc&){return BC_RESOURCE;}catch(...){return BC_FAILED;}
}
#define I64_T {BC_I64,nullptr,0}
#define BYTES_T {BC_BYTES,nullptr,65536}
static const BindCPort number_ports[]={{"value",I64_T}};
static const BindCPort join_ports[]={{"left",BYTES_T},{"right",BYTES_T}};
static const BindCOperation operations[]={
    {"format_i64",1,number_ports,BYTES_T,0,bind_cpp_format_adapter},
    {"join_bytes",2,join_ports,BYTES_T,0,bind_cpp_join_adapter}
};
extern "C" const BindCManifest bind_std_cpp_v1={
    BIND_C_MAGIC,BIND_C_ABI_VERSION,0x01020304,
    sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),
    "BindCpp","1",0,nullptr,0,nullptr,2,operations
};
