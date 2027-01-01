#include "inventory.h"
#include <stdio.h>
int main(void) {
    long index, delta, price;
    while (scanf("%ld %ld %ld", &index, &delta, &price) == 3) {
        printf("%ld\n", stock_checkout(index, delta, price));
    }
    return feof(stdin) ? 0 : 1;
}
