#include "handler_api.h"
long checkout(long mode, long amount) {
    handler_fn current = &base_price;
    if (mode != 0L) {
        current = register_handler(mode, &discount_price);
    }
    long first = apply_handler(current, amount);
    if (mode == 2L) {
        current = &base_price;
    }
    long second = apply_handler(current, amount);
    return first * 1000L + second;
}
