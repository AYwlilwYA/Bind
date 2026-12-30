#ifndef BIND_BYTE_VIEW_V1_H
#define BIND_BYTE_VIEW_V1_H
#include <stdint.h>
#include <stddef.h>
/* Borrowed output: no transfer of ownership. The caller must keep data alive
   and readable/stable for every use. Layout is fixed Linux AMD64 SysV only. */
struct bind_byte_view_v1 { const uint8_t *data; uint64_t length; };
#if defined(__cplusplus)
static_assert(sizeof(struct bind_byte_view_v1)==16,"Bind borrowed view ABI size");
static_assert(alignof(struct bind_byte_view_v1)==8,"Bind borrowed view ABI alignment");
static_assert(offsetof(struct bind_byte_view_v1,data)==0,"Bind view data offset");
static_assert(offsetof(struct bind_byte_view_v1,length)==8,"Bind view length offset");
#else
_Static_assert(sizeof(struct bind_byte_view_v1)==16,"Bind borrowed view ABI size");
_Static_assert(_Alignof(struct bind_byte_view_v1)==8,"Bind borrowed view ABI alignment");
_Static_assert(offsetof(struct bind_byte_view_v1,data)==0,"Bind view data offset");
_Static_assert(offsetof(struct bind_byte_view_v1,length)==8,"Bind view length offset");
#endif
enum bind_view_status_v1 {
 BIND_VIEW_VALUE=0, BIND_VIEW_OVERFLOW=1, BIND_VIEW_BUDGET=2,
 BIND_VIEW_BAD_ARGUMENT=3, BIND_VIEW_DIVIDE_ZERO=4, BIND_VIEW_BOUNDS=5
};
#endif
