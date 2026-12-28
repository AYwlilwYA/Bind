#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"

/* C11 scalar projection: stable definition and port IDs are in the projection map. */
int64_t add(int64_t left, int64_t right);

int64_t add(int64_t left, int64_t right) {
    return bind_add(left, right);
}
