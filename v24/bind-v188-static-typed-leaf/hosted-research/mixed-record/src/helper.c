#include "mixed.h"
long adjust(struct Mixed *p, long x) {
    long prior = (long)p->count;
    if (x < 0L) { p->count = -2147483647; } else { p->count = 2147483647; }
    return p->total + prior + (long)p->count;
}
