#pragma once
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
int bind_sqlite_session_configure(void);
void bind_sqlite_session_shutdown(void);
uint64_t bind_sqlite_session_stats(unsigned field);
extern const BindCManifest bind_sqlite_session_v1;
#ifdef __cplusplus
}
#endif
