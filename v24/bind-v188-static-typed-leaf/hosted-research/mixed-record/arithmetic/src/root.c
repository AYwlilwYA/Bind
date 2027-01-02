#include "mixed.h"
long compute(long x) {
    struct Mixed b = {5L, 3};
    long r = adjust(&b,x);
    return r + (long)b.count;
}
