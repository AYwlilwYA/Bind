#include "inventory.h"
long stock_checkout(long index, long delta, long price) {
    struct Inventory a = {0L};
    struct Inventory b = {7L, {2L, -1L}};
    struct Inventory c = {5L, {3L}, -4L};
    if (index < 0L || index >= 4L) {
        return -100L;
    }
    long na = stock_adjust(&a, index, delta);
    long nb = stock_adjust(&b, index, delta);
    long nc = stock_adjust(&c, index, delta);
    long sa = stock_quote(&a, index, price);
    long sb = stock_quote(&b, index, price);
    long sc = stock_quote(&c, index, price);
    return na + nb + nc + sa + sb + sc;
}
