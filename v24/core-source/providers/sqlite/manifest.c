/* Actual standalone C BindC manifest against existing locked BindC ABI.
 * The SQLite adapter uses an opaque, exact-version local DSO C API cut.
 * Not registered into any current Bind runtime. */
#include "bind_c_abi.h"
#include <stddef.h>
#include <stdint.h>

/* Implementations in sqlite_provider.c. Connection stays opaque. */
extern int bind_db_open_memory(const BindCArg*,size_t,BindCResult*);
extern int bind_db_exec(const BindCArg*,size_t,BindCResult*);
extern int bind_db_query(const BindCArg*,size_t,BindCResult*);
extern void bind_db_release(void*);

typedef struct DbExecResult { int64_t sqlite_code; int64_t changes; } DbExecResult;
#define SQL_T {BC_BYTES,NULL,8192}
#define PARAM_T {BC_BYTES,NULL,16384}
#define ROW_T {BC_BYTES,NULL,65536}
#define DB_T {BC_HANDLE,"Bind.DB.Connection",0}
#define EXEC_T {BC_STRUCT,"Bind.DB.ExecResult",0}
#define UNIT_T {BC_UNIT,NULL,0}
static const BindCPort statement_ports[]={
    {"db",DB_T},{"sql",SQL_T},{"bindings",PARAM_T}
};
static const BindCPort close_ports[]={{"db",DB_T}};
static const BindCField exec_fields[]={
    {"sqlite_code",BC_I64,offsetof(DbExecResult,sqlite_code)},
    {"changes",BC_I64,offsetof(DbExecResult,changes)}
};
static const BindCLayout layouts[]={
    {"Bind.DB.ExecResult",sizeof(DbExecResult),_Alignof(DbExecResult),2,exec_fields}
};
static const BindCResource resources[]={{"Bind.DB.Connection",bind_db_release}};
static const BindCOperation operations[]={
    {"open_memory",0,NULL,DB_T,0,bind_db_open_memory},
    {"exec",3,statement_ports,EXEC_T,0,bind_db_exec},
    {"query",3,statement_ports,ROW_T,0,bind_db_query},
    {"close",1,close_ports,UNIT_T,BC_RELEASE_HANDLE,NULL}
};
const BindCManifest bind_sqlite_memory_v1={
    BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),
    sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),
    sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.DB","1",
    1,layouts,1,resources,4,operations
};
