#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"

/* C11 scalar projection: stable definition and port IDs are in the projection map. */
bool f(int64_t n);

bool f(int64_t n) {
    return ((n < 0LL) && (bind_div(1LL, n) > 0LL));
}
