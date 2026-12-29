#ifndef BIND_DIRECTORY_TRANSPORT_H
#define BIND_DIRECTORY_TRANSPORT_H
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
// Host driver configuration only. No graph host, port, deadline or resource handle.
int bind_directory_configure(const char* path,unsigned max_entries);
void bind_directory_shutdown(void);
uint64_t bind_directory_stats(unsigned index);
const char* bind_directory_status(void);
extern const BindCManifest bind_directory_transport_v1;
#ifdef __cplusplus
}
#endif
#endif
