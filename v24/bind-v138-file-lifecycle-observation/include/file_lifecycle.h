#ifndef BIND_FILE_LIFECYCLE_H
#define BIND_FILE_LIFECYCLE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Diagnostics only. Narrow synchronous stdlib-stream setup activates this
   explicitly. Never a graph import, endpoint grant, fd or path escape. */
enum { BFL_OPEN=1,BFL_DUP,BFL_READ,BFL_WRITE,BFL_CLOSE,BFL_PUBLISH,BFL_RETURN };
enum { BFL_INPUT=1,BFL_DIRECTORY,BFL_STAGE,BFL_PROVIDER_INPUT,BFL_PROVIDER_OUTPUT };
typedef struct { uint32_t seq,id,parent,kind,role,ok; uint64_t bytes; } BindFileLifecycleEvent;
void bind_bfl_begin(void);
int bind_bfl_enabled(void);
void bind_bfl_incomplete(void);
uint32_t bind_bfl_acquire(unsigned kind,unsigned role,uint32_t parent,int success);
void bind_bfl_parents(uint32_t input,uint32_t output);
void bind_bfl_event(unsigned kind,unsigned role,uint32_t id,int success,uint64_t bytes);
int bind_bfl_close(int fd,unsigned role,uint32_t id);
unsigned bind_bfl_count(void);
int bind_bfl_complete(void);
int bind_bfl_get(unsigned index,BindFileLifecycleEvent *out);
#ifdef __cplusplus
}
#endif
#endif
