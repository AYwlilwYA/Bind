#include "inventory.h"
long stock_adjust(struct Inventory *p, long index, long delta) {
    if (index < 0L || index >= 4L) {
        return -100L;
    }
    long next = p->slots[index] + delta;
    p->slots[index] = next;
    p->base = p->base + delta;
    return next;
}
