#pragma once
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
int bind_server_configure(unsigned port,unsigned timeout_ms,unsigned request_cap,unsigned response_cap);
void bind_server_shutdown(void);
uint64_t bind_server_stats(unsigned index);
const char* bind_server_status(void);
extern const BindCManifest bind_loopback_server_v1;
#ifdef __cplusplus
}
#endif
