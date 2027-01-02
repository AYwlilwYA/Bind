#include <stdint.h>
/* Original closed settlement calculation; no OS API, external effects or pointers. */
int64_t charge(int64_t quantity, int64_t unit) {
    return quantity * unit;
}
int64_t cap(int64_t amount, int64_t limit) {
    int64_t result = amount;
    if (amount > limit) { result = limit; }
    return result;
}
int64_t settlement(int64_t quantity, int64_t unit, int64_t limit) {
    int64_t total = charge(quantity, unit);
    return cap(total, limit);
}
