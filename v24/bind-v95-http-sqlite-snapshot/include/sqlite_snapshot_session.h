#pragma once
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
int bind_snapshot_session_configure(const char*input,const char*output);
void bind_snapshot_session_shutdown(void);
uint64_t bind_snapshot_session_stats(unsigned field);
extern const BindCManifest bind_snapshot_session_v1;
extern const BindCManifest bind_sqlite_snapshot_v1;
size_t bind_db_snapshot_stats(unsigned field);
#ifdef __cplusplus
}
#endif
