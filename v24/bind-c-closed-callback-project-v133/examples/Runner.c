#include <stdio.h>
#include <limits.h>
#include <stdint.h>
#include "sort_api.h"
_Static_assert(sizeof(long)==8 && CHAR_BIT==8, "actual LP64 long ABI");
int main(void) {
    long mode,a,b,c,rank;
    while(scanf("%ld %ld %ld %ld %ld",&mode,&a,&b,&c,&rank)==5) {
        /* Pointer equality is independent C verifier evidence only, not
           translated/source-subset pointer comparison. */
        order_fn cb=choose_order(mode);
        const char *name=cb==&ascending?"ascending":cb==&descending?"descending":"unknown";
        long value=ranked(mode,a,b,c,rank);
        printf("%ld %s\n",value,name);
    }
    return ferror(stdin)?2:0;
}
