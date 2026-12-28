#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"

/* C11 scalar projection: stable definition and port IDs are in the projection map. */
int64_t bind_f_main(int64_t source);

int64_t bind_f_main(int64_t source) {
    int64_t i;
    int64_t sum;
    sum = 0LL;
    i = 1LL;
    if ((source < 0LL)) {
        return 0LL;
    } else {
    }
    while ((i <= source)) {
        sum = bind_add(sum, i);
        i = bind_add(i, 1LL);
    }
    return sum;
}
