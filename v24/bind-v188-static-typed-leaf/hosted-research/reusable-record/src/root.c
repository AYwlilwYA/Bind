#include "box.h"
long compute(long x) {
    struct Box b={5L,1L};
    long r=adjust(&b,x);
    return r+b.units;
}
