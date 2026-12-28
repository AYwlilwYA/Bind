#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"

/* C11 scalar projection: stable definition and port IDs are in the projection map. */
int64_t arith_affine(int64_t offset, int64_t sample, int64_t weight);
int64_t arith_bounded(int64_t ceiling, int64_t n);
int64_t audit_divide(void);
int64_t audit_overflow(void);
int64_t audit_wrapper(int64_t cap, int64_t n);

int64_t arith_affine(int64_t offset, int64_t sample, int64_t weight) {
    return bind_sub(bind_mul(sample, weight), offset);
}

int64_t arith_bounded(int64_t ceiling, int64_t n) {
    if ((n < 0LL)) {
        return 0LL;
    }
    if ((n > ceiling)) {
        return ceiling;
    }
    return n;
}

int64_t audit_divide(void) {
    return bind_div(13LL, 0LL);
}

int64_t audit_overflow(void) {
    return bind_add(INT64_MAX, 1LL);
}

int64_t audit_wrapper(int64_t cap, int64_t n) {
    return arith_bounded(cap, n);
}
