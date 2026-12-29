/* Audited narrow public SQLite C API declarations for Linux AMD64 LP64.
 * This is NOT the absent sqlite3.h, nor reconstructed SQLite internals.
 * All sqlite3/sqlite3_stmt structures are opaque. Actual function addresses
 * resolved from exact trusted versioned DSO; standalone test exercises ABI.
 * A production header-based build should additionally compile exact signatures
 * against official version-matching sqlite3.h.
 */
#ifndef BIND_SQLITE3_OPAQUE_API_CUT_H
#define BIND_SQLITE3_OPAQUE_API_CUT_H
#include <stdint.h>
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
typedef long long sqlite3_int64;
typedef unsigned long long sqlite3_uint64;
typedef void (*sqlite3_destructor_type)(void*);
typedef int (*bind_sqlite_authorizer)(void*,int,const char*,const char*,const char*,const char*);
typedef int (*bind_sqlite_progress)(void*);
typedef int (*bind_sqlite_exec_cb)(void*,int,char**,char**);
#define BIND_SQLITE_API(X) \
 X(const char*,libversion, (void)) \
 X(int,libversion_number, (void)) \
 X(const char*,sourceid, (void)) \
 X(int,threadsafe, (void)) \
 X(int,open_v2, (const char*,sqlite3**,int,const char*)) \
 X(int,close_v2, (sqlite3*)) \
 X(int,extended_result_codes,(sqlite3*,int)) \
 X(int,enable_load_extension,(sqlite3*,int)) \
 X(int,db_config,(sqlite3*,int,...)) \
 X(int,exec,(sqlite3*,const char*,bind_sqlite_exec_cb,void*,char**)) \
 X(int,limit,(sqlite3*,int,int)) \
 X(int,set_authorizer,(sqlite3*,bind_sqlite_authorizer,void*)) \
 X(void,progress_handler,(sqlite3*,int,bind_sqlite_progress,void*)) \
 X(int,prepare_v3,(sqlite3*,const char*,int,unsigned int,sqlite3_stmt**,const char**)) \
 X(int,bind_parameter_count,(sqlite3_stmt*)) \
 X(const char*,bind_parameter_name,(sqlite3_stmt*,int)) \
 X(int,bind_null,(sqlite3_stmt*,int)) \
 X(int,bind_int64,(sqlite3_stmt*,int,sqlite3_int64)) \
 X(int,bind_text64,(sqlite3_stmt*,int,const char*,sqlite3_uint64,sqlite3_destructor_type,unsigned char)) \
 X(int,bind_blob64,(sqlite3_stmt*,int,const void*,sqlite3_uint64,sqlite3_destructor_type)) \
 X(int,stmt_readonly,(sqlite3_stmt*)) \
 X(int,column_count,(sqlite3_stmt*)) \
 X(const char*,column_name,(sqlite3_stmt*,int)) \
 X(int,step,(sqlite3_stmt*)) \
 X(int,column_type,(sqlite3_stmt*,int)) \
 X(sqlite3_int64,column_int64,(sqlite3_stmt*,int)) \
 X(const unsigned char*,column_text,(sqlite3_stmt*,int)) \
 X(const void*,column_blob,(sqlite3_stmt*,int)) \
 X(int,column_bytes,(sqlite3_stmt*,int)) \
 X(int,finalize,(sqlite3_stmt*)) \
 X(int,extended_errcode,(sqlite3*)) \
 X(int,errcode,(sqlite3*)) \
 X(sqlite3_int64,total_changes64,(sqlite3*)) \
 X(int,get_autocommit,(sqlite3*)) \
 X(sqlite3_stmt*,next_stmt,(sqlite3*,sqlite3_stmt*))
enum {
 BS_OK=0, BS_ERROR=1, BS_PERM=3, BS_NOMEM=7, BS_INTERRUPT=9, BS_TOOBIG=18,
 BS_CONSTRAINT=19, BS_MISMATCH=20, BS_AUTH=23, BS_RANGE=25, BS_ROW=100, BS_DONE=101,
 BS_INTEGER=1, BS_FLOAT=2, BS_TEXT=3, BS_BLOB=4, BS_NULL=5,
 BS_OPEN_READWRITE=0x02,BS_OPEN_CREATE=0x04,BS_OPEN_MEMORY=0x80,BS_OPEN_FULLMUTEX=0x10000,
 BS_UTF8=1,BS_DENY=1,
 BS_CREATE_INDEX=1,BS_CREATE_TABLE=2,BS_DELETE=9,BS_INSERT=18,BS_READ=20,BS_SELECT=21,
 BS_TRANSACTION=22,BS_UPDATE=23,BS_FUNCTION=31,BS_RECURSIVE=33,
 BS_LIMIT_LENGTH=0, BS_LIMIT_SQL_LENGTH=1, BS_LIMIT_COLUMN=2, BS_LIMIT_EXPR_DEPTH=3,
 BS_LIMIT_COMPOUND_SELECT=4, BS_LIMIT_VDBE_OP=5, BS_LIMIT_FUNCTION_ARG=6,
 BS_LIMIT_ATTACHED=7, BS_LIMIT_VARIABLE_NUMBER=9, BS_LIMIT_TRIGGER_DEPTH=10, BS_LIMIT_WORKER_THREADS=11,
 BS_DBCONFIG_DEFENSIVE=1010, BS_DBCONFIG_TRUSTED_SCHEMA=1017
};
#endif
