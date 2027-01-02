#include "record.h"
long set_amount(struct Pair *p, long x) {
    long old=p->amount;
    p->amount=x;
    return p->base+old+p->amount;
}
