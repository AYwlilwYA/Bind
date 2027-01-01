#include "inventory.h"
long stock_quote(const struct Inventory *p, long index, long price) {
    if (index < 0L || index >= 4L) {
        return -100L;
    }
    return p->slots[index] * price + p->base + p->debt;
}
