#include "sort_api.h"
long rank3(order_fn cmp, long a, long b, long c, long rank) {
    long x = a;
    long y = b;
    long z = c;
    long temp = 0L;
    if (cmp(x, y) > 0L) {
        temp = x;
        x = y;
        y = temp;
    }
    if (cmp(y, z) > 0L) {
        temp = y;
        y = z;
        z = temp;
    }
    if (cmp(x, y) > 0L) {
        temp = x;
        x = y;
        y = temp;
    }
    if (rank == 0L) return x;
    if (rank == 1L) return y;
    return z;
}
long ranked(long mode, long a, long b, long c, long rank) {
    order_fn cmp = choose_order(mode);
    return rank3(cmp, a, b, c, rank);
}
