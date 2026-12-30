#include "memory.h"
u8 write_read(u8 *a, const u8 *b, u8 v) { *a=v; return *b; }
u8 read_byte(const u8 *p) { return *p; }
