#include "rates.h"
long invoice(long count, long unit, long adjustment, long den) {
    long total = batches(count, unit, adjustment);
    long score = band(total, den);
    if (!(count < 0L) && (score == 3L || den == 0L)) {
        total = total + score;
    } else {
        total = total - 1L;
    }
    return total;
}
