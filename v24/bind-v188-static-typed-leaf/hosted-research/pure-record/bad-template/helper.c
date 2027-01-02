#include "record.h"
long set_amount(struct Pair *p, long x) {
    long old=p->amunt;
    p->amount=x;
    return p->base+old+p->amunt;
}
