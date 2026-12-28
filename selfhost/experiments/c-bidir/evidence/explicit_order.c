#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"

/* C11 scalar projection: stable definition and port IDs are in the projection map. */
int64_t f(void);

int64_t f(void) {
    int64_t x;
    int64_t y;
    x = bind_div(1LL, 0LL);
    y = bind_add(INT64_MAX, 1LL);
    return bind_add(x, y);
}
