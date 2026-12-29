#include "bind_c_abi.h"
#include <stddef.h>
#include <stdint.h>
extern int bind_db_open_snapshot(const BindCArg*,size_t,BindCResult*);
extern int bind_db_exec(const BindCArg*,size_t,BindCResult*);
extern int bind_db_query(const BindCArg*,size_t,BindCResult*);
extern int bind_db_publish_snapshot(const BindCArg*,size_t,BindCResult*);
extern void bind_db_release(void*);
typedef struct DbExecResult {int64_t sqlite_code,changes;} DbExecResult;
typedef struct PublishResult {int64_t status,bytes;} PublishResult;
#define SQL_T {BC_BYTES,NULL,8192}
#define PARAM_T {BC_BYTES,NULL,16384}
#define ROW_T {BC_BYTES,NULL,65536}
#define DB_T {BC_HANDLE,"Bind.DB.Snapshot.Connection",0}
#define EXEC_T {BC_STRUCT,"Bind.DB.Snapshot.ExecResult",0}
#define PUB_T {BC_STRUCT,"Bind.DB.Snapshot.PublishResult",0}
#define UNIT_T {BC_UNIT,NULL,0}
static const BindCPort stmt[]={{"db",DB_T},{"sql",SQL_T},{"bindings",PARAM_T}};
static const BindCPort db[]={{"db",DB_T}};
static const BindCField exec_fields[]={{"sqlite_code",BC_I64,offsetof(DbExecResult,sqlite_code)},{"changes",BC_I64,offsetof(DbExecResult,changes)}};
static const BindCField pub_fields[]={{"status",BC_I64,offsetof(PublishResult,status)},{"bytes",BC_I64,offsetof(PublishResult,bytes)}};
static const BindCLayout layouts[]={{"Bind.DB.Snapshot.ExecResult",sizeof(DbExecResult),_Alignof(DbExecResult),2,exec_fields},{"Bind.DB.Snapshot.PublishResult",sizeof(PublishResult),_Alignof(PublishResult),2,pub_fields}};
static const BindCResource resources[]={{"Bind.DB.Snapshot.Connection",bind_db_release}};
static const BindCOperation ops[]={{"open_snapshot",0,NULL,DB_T,0,bind_db_open_snapshot},{"exec",3,stmt,EXEC_T,0,bind_db_exec},{"query",3,stmt,ROW_T,0,bind_db_query},{"publish",1,db,PUB_T,0,bind_db_publish_snapshot},{"close",1,db,UNIT_T,BC_RELEASE_HANDLE,NULL}};
const BindCManifest bind_sqlite_snapshot_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.DB.Snapshot","1",2,layouts,1,resources,5,ops};
