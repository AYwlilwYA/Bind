/* Test-only harness; no copied body or translated/exported static symbol. */
#include "sqlite_provider.c"
int main(void) {
    unsigned long n;
    uint8_t b[64];
    while (scanf("%lu",&n)==1) {
        if (n>sizeof b) return 2;
        for (unsigned long i=0;i<n;i++) {unsigned z;if(scanf("%u",&z)!=1||z>255)return 3;b[i]=(uint8_t)z;}
        printf("%d ",utf8(b,n));
        if(n<=8) printf("%llu\n",(unsigned long long)le(b,n));else printf("-\n");
    }
    return 0;
}
