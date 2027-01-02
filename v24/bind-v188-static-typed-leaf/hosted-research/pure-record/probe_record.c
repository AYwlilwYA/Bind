#include <stdio.h>
long quote(long x);
int main(void) { long x; while(scanf("%ld",&x)==1) printf("%ld\n",quote(x)); return 0; }
