#ifndef BIND_C_ABI_H
#define BIND_C_ABI_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

/* Local, native C ABI v1. The adapter is compiled alongside the known
   original C signatures. Source graphs never supply a symbol/address. */
#define BIND_C_MAGIC UINT64_C(0x42494e4443563031)
#define BIND_C_ABI_VERSION UINT32_C(1)
enum BindCKind { BC_UNIT=0, BC_I64=1, BC_BOOL=2, BC_BYTES=3, BC_STRUCT=4, BC_HANDLE=5 };
enum BindCStatus { BC_OK=0, BC_BAD_ARGUMENT=1, BC_OVERFLOW=2, BC_RESOURCE=3, BC_FAILED=4 };
enum BindCFlags { BC_RELEASE_HANDLE=1 };
typedef struct BindCType { uint32_t kind; const char* identity; size_t bound; } BindCType;
typedef struct BindCPort { const char* id; BindCType type; } BindCPort;
typedef struct BindCField { const char* id; uint32_t kind; size_t offset; } BindCField;
typedef struct BindCLayout {
    const char* id; size_t size; size_t alignment;
    size_t field_count; const BindCField* fields;
} BindCLayout;
typedef void (*BindCRelease)(void*);
typedef struct BindCResource { const char* id; BindCRelease release; } BindCResource;
typedef struct BindCArg {
    uint32_t kind;
    int64_t number;
    const uint8_t* data;
    size_t size;
    void* handle;
} BindCArg;
typedef struct BindCResult {
    uint32_t kind;
    int64_t number;
    /* Caller supplies address and capacity for approved bytes/struct result.
       Adapter must not replace them or write more than capacity. */
    uint8_t* data;
    size_t capacity,size;
    void* handle;
} BindCResult;
typedef int (*BindCInvoke)(const BindCArg*,size_t,BindCResult*);
typedef struct BindCOperation {
    const char* name;
    size_t argc;
    const BindCPort* ports;
    BindCType result;
    uint32_t flags;
    BindCInvoke invoke;
} BindCOperation;
typedef struct BindCManifest {
    uint64_t magic;
    uint32_t abi_version, endian_tag;
    size_t manifest_size,arg_size,result_size,pointer_size,size_t_size,i64_size;
    const char* package;
    const char* version;
    size_t layout_count;
    const BindCLayout* layouts;
    size_t resource_count;
    const BindCResource* resources;
    size_t operation_count;
    const BindCOperation* operations;
} BindCManifest;
/* This is a statically linked, explicitly trusted C data export. */
extern const BindCManifest bind_builtin_c_v1;
/* Host diagnostic for exercising real handle cleanup; not a graph operation. */
size_t bind_builtin_c_live_counters(void);
#ifdef __cplusplus
}
#endif
#endif
