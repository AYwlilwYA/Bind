#include "sort_api.h"
long ascending(long a, long b) {
    if (a < b) return -1L;
    if (a > b) return 1L;
    return 0L;
}
long descending(long a, long b) {
    if (a > b) return -1L;
    if (a < b) return 1L;
    return 0L;
}
order_fn choose_order(long mode) {
    if (mode == 1L) return &ascending;
    return &descending;
}
