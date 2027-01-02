#include "mixed.h"
long adjust(struct Mixed *p, long x) {
    if (x == 0L) { p->count = 2147483647; p->count = p->count + 1; }
    else if (x == 1L) { p->count = -2147483647; p->count = p->count - 2; }
    else if (x == 2L) { p->count = 1073741824; p->count = p->count * 2; }
    else if (x < 0L) { p->count = p->count - 2; }
    else if (x < 10L) { p->count = p->count + 1; }
    else { p->count = p->count * 2; }
    return p->total + (long)p->count;
}
