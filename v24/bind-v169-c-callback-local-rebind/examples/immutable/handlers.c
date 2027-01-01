#include "handler_api.h"
long base_price(long amount) {
    return amount + 3L;
}
long discount_price(long amount) {
    return amount - 2L;
}
handler_fn register_handler(long mode, handler_fn next) {
    if (mode == 0L) return &base_price;
    return next;
}
handler_fn after_handler(long mode, handler_fn current) {
    if (mode == 2L) return &base_price;
    return current;
}
long apply_handler(handler_fn current, long amount) {
    return current(amount);
}
