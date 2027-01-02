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
extern const BindCManifest bind_std_input_v1;
uint64_t bind_std_input_stats(unsigned which);
size_t bind_std_host_live_streams(void); /* diagnostic, never a graph import */
#ifdef __cplusplus
}
#endif
#endif
#ifdef __cplusplus
extern "C" {
#endif
extern const BindCManifest bind_std_output_v1;
int bind_std_stream_configure(int in,int out);
uint64_t bind_std_output_stats(unsigned which);
extern const BindCManifest bind_std_input_pair_v1;
int bind_std_pair_stream_configure(int first,int second,int out);
uint64_t bind_std_pair_input_stats(unsigned slot,unsigned which);
#ifdef __cplusplus
}
#endif
