#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"

/* C11 scalar projection: stable definition and port IDs are in the projection map. */
int64_t a_b(int64_t port);
int64_t bind_f_a_b_h648fa9b31bc7(void);
int64_t audit_entry(void);

int64_t a_b(int64_t port) {
    return port;
}

int64_t bind_f_a_b_h648fa9b31bc7(void) {
    return 2LL;
}

int64_t audit_entry(void) {
    int64_t bind_v_a_b_h648fa9b31bc7;
    bind_v_a_b_h648fa9b31bc7 = 9LL;
    return a_b(bind_v_a_b_h648fa9b31bc7);
}
