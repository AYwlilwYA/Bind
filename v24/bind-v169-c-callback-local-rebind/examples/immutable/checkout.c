#include "handler_api.h"
long checkout(long mode, long amount) {
    handler_fn current = register_handler(mode, &discount_price);
    long first = apply_handler(current, amount);
    handler_fn final = after_handler(mode, current);
    long second = apply_handler(final, amount);
    return first * 1000L + second;
}
