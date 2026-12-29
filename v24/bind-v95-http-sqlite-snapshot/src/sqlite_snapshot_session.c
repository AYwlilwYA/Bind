/* Host-owned one immutable-snapshot working session for the exact existing sealed
 * Bind.DB provider. No new SQL engine, no new runtime resource semantics,
 * no graph handle/path/connection selector. The adapter only splits a
 * bounded BDS1 request envelope into original SQL+unchanged BDB1 bindings.
 * The actual old provider authorizer, query framing and transaction logic
 * remain solely authoritative. */
#include "sqlite_snapshot_session.h"
#include <string.h>
#include <stdint.h>
extern const BindCManifest bind_sqlite_snapshot_v1;
extern int bind_db_prepare_verified(void);
extern int bind_db_snapshot_configure(const char*,const char*);
extern int bind_db_publish_snapshot(const BindCArg*,size_t,BindCResult*);
extern int bind_db_open_snapshot(const BindCArg*,size_t,BindCResult*);
extern int bind_db_exec(const BindCArg*,size_t,BindCResult*);
extern int bind_db_query(const BindCArg*,size_t,BindCResult*);
extern void bind_db_release(void*);
extern uint64_t bind_db_open_total(void);
extern uint64_t bind_db_release_total(void);
extern size_t bind_db_live_connections(void);
extern size_t bind_db_close_failures(void);
extern int bind_db_image_verified(void);
#define SQL_MAX 8192u
#define PARAM_MAX 16384u
#define REQUEST_MAX (6+SQL_MAX+PARAM_MAX)
#define RESPONSE_MAX 65536u
static unsigned configured,write_scope;
static uint64_t publish_calls;
static int64_t publish_status,published_size;
static void* db;
static uint64_t exec_calls,query_calls,exec_success,exec_sql_error,query_success,query_sql_error;
static int64_t last_sqlite_code;
static int exact_name(const char*a,const char*b){return a&&strcmp(a,b)==0;}
static int equal_type(const BindCType*t,unsigned k,const char*id,size_t bound){return t&&t->kind==k&&((!t->identity&&!id)||exact_name(t->identity,id))&&t->bound==bound;}
/* Existing original static manifest verified by the ordinary HostRegistry
 * as well. Pin exact role names, port order, operation function pointers and
 * old result layout; never permit graph selection of any pointer. */
static int manifest_ok(void){
 const BindCManifest*m=&bind_sqlite_snapshot_v1;if(m->magic!=BIND_C_MAGIC||m->abi_version!=BIND_C_ABI_VERSION||!exact_name(m->package,"Bind.DB.Snapshot")||!exact_name(m->version,"1")||m->resource_count!=1||m->layout_count!=2||m->operation_count!=5)return 0;
 const BindCResource*res=m->resources;if(!res||!exact_name(res->id,"Bind.DB.Snapshot.Connection")||res->release!=bind_db_release)return 0;
 const BindCLayout*l=m->layouts;if(!l||!exact_name(l->id,"Bind.DB.Snapshot.ExecResult")||l->size!=16||l->alignment!=8||l->field_count!=2||!l->fields)return 0;
 if(!exact_name(l->fields[0].id,"sqlite_code")||l->fields[0].kind!=BC_I64||l->fields[0].offset!=0||!exact_name(l->fields[1].id,"changes")||l->fields[1].kind!=BC_I64||l->fields[1].offset!=8)return 0;
 const BindCLayout*pub=m->layouts+1;if(!exact_name(pub->id,"Bind.DB.Snapshot.PublishResult")||pub->size!=16||pub->alignment!=8||pub->field_count!=2||!pub->fields||!exact_name(pub->fields[0].id,"status")||pub->fields[0].kind!=BC_I64||pub->fields[0].offset!=0||!exact_name(pub->fields[1].id,"bytes")||pub->fields[1].kind!=BC_I64||pub->fields[1].offset!=8)return 0;
 const BindCOperation*op=m->operations;if(!op)return 0;
 const BindCOperation*open=NULL,*exec=NULL,*query=NULL,*close=NULL,*publish=NULL;
 for(unsigned i=0;i<5;++i){if(exact_name(op[i].name,"open_snapshot"))open=op+i;else if(exact_name(op[i].name,"exec"))exec=op+i;else if(exact_name(op[i].name,"query"))query=op+i;else if(exact_name(op[i].name,"close"))close=op+i;else if(exact_name(op[i].name,"publish"))publish=op+i;else return 0;}
 if(!open||!exec||!query||!close||!publish||open->argc||open->invoke!=bind_db_open_snapshot||!equal_type(&open->result,BC_HANDLE,"Bind.DB.Snapshot.Connection",0)||open->flags)return 0;
 if(exec->invoke!=bind_db_exec||query->invoke!=bind_db_query||exec->argc!=3||query->argc!=3||!exec->ports||!query->ports||exec->flags||query->flags)return 0;
 for(unsigned i=0;i<3;++i){const BindCPort*p=exec->ports+i,*q=query->ports+i;
  if(!exact_name(p->id,q->id)||p->type.kind!=q->type.kind||p->type.bound!=q->type.bound||((p->type.identity||q->type.identity)&&!exact_name(p->type.identity,q->type.identity)))return 0;}
 if(!exact_name(exec->ports[0].id,"db")||!equal_type(&exec->ports[0].type,BC_HANDLE,"Bind.DB.Snapshot.Connection",0)||!exact_name(exec->ports[1].id,"sql")||!equal_type(&exec->ports[1].type,BC_BYTES,NULL,SQL_MAX)||!exact_name(exec->ports[2].id,"bindings")||!equal_type(&exec->ports[2].type,BC_BYTES,NULL,PARAM_MAX))return 0;
 if(!equal_type(&exec->result,BC_STRUCT,"Bind.DB.Snapshot.ExecResult",0)||!equal_type(&query->result,BC_BYTES,NULL,RESPONSE_MAX)||close->argc!=1||close->flags!=BC_RELEASE_HANDLE||!close->ports||!exact_name(close->ports[0].id,"db")||!equal_type(&close->ports[0].type,BC_HANDLE,"Bind.DB.Snapshot.Connection",0)||!equal_type(&close->result,BC_UNIT,NULL,0))return 0;
 if(publish->argc!=1||publish->flags||publish->invoke!=bind_db_publish_snapshot||!publish->ports||!exact_name(publish->ports[0].id,"db")||!equal_type(&publish->ports[0].type,BC_HANDLE,"Bind.DB.Snapshot.Connection",0)||!equal_type(&publish->result,BC_STRUCT,"Bind.DB.Snapshot.PublishResult",0))return 0;
 return 1;
}
int bind_snapshot_session_configure(const char*input,const char*output){if(configured||db||!manifest_ok())return 5;if(!input&&!output)return 1;if(bind_db_prepare_verified()!=BC_OK||!bind_db_image_verified())return 5;int rc=bind_db_snapshot_configure(input,output);if(rc)return rc;configured=1;write_scope=output!=NULL;return 0;}
void bind_snapshot_session_shutdown(void){if(db){bind_db_release(db);db=NULL;}configured=2;}
uint64_t bind_snapshot_session_stats(unsigned i){switch(i){case 0:return exec_calls;case 1:return query_calls;case 2:return exec_success;case 3:return exec_sql_error;case 4:return query_success;case 5:return query_sql_error;case 6:return (uint64_t)last_sqlite_code;case 7:return publish_calls;case 8:return (uint64_t)publish_status;case 9:return (uint64_t)published_size;default:return 0;}}
static int unwrap(const BindCArg*a,size_t n,BindCResult*r,BindCArg args[3]){
 if(configured!=1||!a||n!=1||a[0].kind!=BC_BYTES||!a[0].data||a[0].size<13||a[0].size>REQUEST_MAX||memcmp(a[0].data,"BDS1",4)||!r||r->kind!=BC_BYTES||!r->data||r->size||r->handle)return BC_BAD_ARGUMENT;
 size_t sql=(size_t)a[0].data[4]+(size_t)a[0].data[5]*256;size_t remaining=a[0].size-6;
 if(sql<1||sql>SQL_MAX||sql>remaining||remaining-sql<6||remaining-sql>PARAM_MAX)return BC_BAD_ARGUMENT;
 if(!db){BindCResult opened={.kind=BC_HANDLE};int rc=bind_db_open_snapshot(NULL,0,&opened);if(rc!=BC_OK||!opened.handle)return rc==BC_OK?BC_FAILED:rc;db=opened.handle;}
 args[0]=(BindCArg){.kind=BC_HANDLE,.handle=db};args[1]=(BindCArg){.kind=BC_BYTES,.data=a[0].data+6,.size=sql};args[2]=(BindCArg){.kind=BC_BYTES,.data=a[0].data+6+sql,.size=remaining-sql};return BC_OK;
}
static void put_i64(uint8_t*out,int64_t n){uint64_t u;memcpy(&u,&n,8);for(unsigned k=0;k<8;++k)out[k]=(uint8_t)(u>>(8*k));}
static int execute(const BindCArg*a,size_t n,BindCResult*r){
 BindCArg args[3];if(!write_scope||!r||r->capacity<16)return BC_BAD_ARGUMENT;
 int rc=unwrap(a,n,r,args);if(rc!=BC_OK)return rc;++exec_calls;
 uint8_t bytes[16];BindCResult actual={.kind=BC_STRUCT,.data=bytes,.capacity=sizeof bytes};rc=bind_db_exec(args,3,&actual);
 if(rc!=BC_OK||actual.size!=sizeof bytes||actual.data!=bytes)return rc==BC_OK?BC_FAILED:rc;
 int64_t code,changes;memcpy(&code,bytes,8);memcpy(&changes,bytes+8,8);last_sqlite_code=code;
 if(code==0)++exec_success;else ++exec_sql_error;
 put_i64(r->data,code);put_i64(r->data+8,changes);r->size=16;return BC_OK;
}
static int query(const BindCArg*a,size_t n,BindCResult*r){
 BindCArg args[3];if(!r||r->capacity<RESPONSE_MAX)return BC_BAD_ARGUMENT;
 int rc=unwrap(a,n,r,args);if(rc!=BC_OK)return rc;++query_calls;
 BindCResult actual={.kind=BC_BYTES,.data=r->data,.capacity=RESPONSE_MAX};rc=bind_db_query(args,3,&actual);
 if(rc!=BC_OK||actual.data!=r->data||actual.size<12||actual.size>RESPONSE_MAX||memcmp(actual.data,"BQR1",4))return rc==BC_OK?BC_FAILED:rc;
 uint32_t code=(uint32_t)actual.data[4]|((uint32_t)actual.data[5]<<8)|((uint32_t)actual.data[6]<<16)|((uint32_t)actual.data[7]<<24);last_sqlite_code=code;
 if(code==0)++query_success;else ++query_sql_error;r->size=actual.size;return BC_OK;
}
static int publish(const BindCArg*a,size_t n,BindCResult*r){
 if(configured!=1||!write_scope||!a||n!=1||a[0].kind!=BC_BYTES||!a[0].data||a[0].size!=4||memcmp(a[0].data,"BSP1",4)||!r||r->kind!=BC_BYTES||!r->data||r->capacity<16||r->size||r->handle)return BC_BAD_ARGUMENT;
 if(!db){BindCResult opened={.kind=BC_HANDLE};int rc=bind_db_open_snapshot(NULL,0,&opened);if(rc!=BC_OK||!opened.handle)return rc==BC_OK?BC_FAILED:rc;db=opened.handle;}
 ++publish_calls;BindCArg arg={.kind=BC_HANDLE,.handle=db};uint8_t bytes[16];BindCResult actual={.kind=BC_STRUCT,.data=bytes,.capacity=sizeof bytes};int rc=bind_db_publish_snapshot(&arg,1,&actual);
 bind_db_release(db);db=NULL;configured=2; // terminal even if underlying status did not publish
 if(rc!=BC_OK||actual.size!=sizeof bytes||actual.data!=bytes)return rc==BC_OK?BC_FAILED:rc;
 memcpy(&publish_status,bytes,8);memcpy(&published_size,bytes+8,8);
 put_i64(r->data,publish_status);put_i64(r->data+8,published_size);r->size=16;return BC_OK;
}
static const BindCPort args[]={{"request",{BC_BYTES,NULL,REQUEST_MAX}}};
static const BindCPort publish_arg[]={{"request",{BC_BYTES,NULL,4}}};
static const BindCOperation ops[]={{"execute",1,args,{BC_BYTES,NULL,16},0,execute},{"query",1,args,{BC_BYTES,NULL,RESPONSE_MAX},0,query},{"publish",1,publish_arg,{BC_BYTES,NULL,16},0,publish}};
const BindCManifest bind_snapshot_session_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.DB.SnapshotSession","1",0,NULL,0,NULL,3,ops};
