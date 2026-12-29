#ifndef BIND_LOOPBACK_TRANSPORT_H
#define BIND_LOOPBACK_TRANSPORT_H
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
// Host driver configuration only. No graph host, port, deadline or resource handle.
int bind_loopback_configure(unsigned port,unsigned timeout_ms,unsigned max_response);
void bind_loopback_shutdown(void);
uint64_t bind_loopback_stats(unsigned index);
const char* bind_loopback_status(void);
extern const BindCManifest bind_loopback_transport_v1;
#ifdef __cplusplus
}
#endif
#endif
