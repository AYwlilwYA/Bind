#include "handler_api.h"
#include <stdio.h>
int main(void) {
    long mode, amount;
    while (scanf("%ld %ld", &mode, &amount) == 2)
        printf("%ld\n", checkout(mode, amount));
    return feof(stdin) ? 0 : 1;
}
