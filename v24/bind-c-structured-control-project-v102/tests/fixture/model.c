#include "rates.h"
long band(long x, long den) {
    long out = 0L;
    if (den != 0L && x / den > 2L) {
        out = 3L;
    } else {
        out = 1L;
    }
    return out;
}
long batches(long count, long unit, long adjustment) {
    long i = 0L;
    long total = 0L;
    long j = 0L;
    while (i < count && i < 6L) {
        if (i % 2L == 0L) {
            total = total + unit;
        } else {
            j = 0L;
            while (j < 2L) {
                total = total + adjustment;
                j = j + 1L;
            }
        }
        if (total > 50L) return total;
        i = i + 1L;
    }
    return total;
}
