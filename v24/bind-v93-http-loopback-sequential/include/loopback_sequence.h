#pragma once
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
int bind_sequence_configure(unsigned port,unsigned timeout_ms,unsigned request_cap,unsigned response_cap,unsigned max_requests);
void bind_sequence_shutdown(void);
uint64_t bind_sequence_stats(unsigned index);
uint64_t bind_sequence_event(unsigned ordinal,unsigned field);
const char* bind_sequence_event_status(unsigned ordinal);
const char* bind_sequence_status(void);
int bind_sequence_completed(void);
extern const BindCManifest bind_loopback_sequence_v1;
#ifdef __cplusplus
}
#endif
