#include "box.h"
long adjust(struct Box *p,long x) {
    long prior=p->units;
    p->units=x;
    return p->fee+prior+p->units;
}
