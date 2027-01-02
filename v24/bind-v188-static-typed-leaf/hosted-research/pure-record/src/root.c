#include "record.h"
long quote(long x) {
    struct Pair a={2L};
    long r=set_amount(&a,x);
    return r+a.amount;
}
