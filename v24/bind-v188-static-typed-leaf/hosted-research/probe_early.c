/* Test only: real original independent static function; no C body copied. */
#include <stdio.h>
#include "early.c"
int main(void) {
    unsigned long n;
    uint8_t b[64];
    while (scanf("%lu",&n)==1) {
        if(n>sizeof b)return 2;
        for(unsigned long i=0;i<n;i++){
            unsigned z;
            if(scanf("%u",&z)!=1||z>255)return 3;
            b[i]=(uint8_t)z;
        }
        printf("%llu\n",(unsigned long long)prefix_score(b,n));
    }
    return 0;
}
