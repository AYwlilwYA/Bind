#ifndef BIND_STDLIB_HOST_H
#define BIND_STDLIB_HOST_H
#include "bind_c_abi.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Trusted host only, one process session. Duplicates already-open regular
   files; -1 disables that endpoint. No source graph can configure paths. */
int bind_std_host_configure(int input_fd,int output_fd);
void bind_std_host_shutdown(void);
extern const BindCManifest bind_std_host_v1;
size_t bind_std_host_live_streams(void); /* diagnostic, never a graph import */
#ifdef __cplusplus
}
#endif
#endif
