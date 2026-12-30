/* Authored test harness for the exact existing static function only.
 * Compile function/data sections and link GC; no SQLite provider call.
 * No arbitrary pointer input. Compare only known logical pointer origins.
 */
#ifndef PROVIDER_SOURCE
#error exact authorized provider source path required
#endif
#include PROVIDER_SOURCE

static unsigned hex_digit(unsigned char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    exit(90);
}
int main(void) {
    unsigned kind, present;
    unsigned long long n;
    char hex[32773];
    static uint8_t arena[16896];
    uint8_t *input=arena+64,*sentinel=arena+16640;
    while (scanf("%u %u %llu %32772s",&kind,&present,&n,hex)==4) {
        if(present>1 || n>16385) return 91;
        size_t chars=strlen(hex);
        if(present) {
            if((n==0 && strcmp(hex,"-")) || (n!=0 && chars!=2*n)) return 92;
            for(size_t i=0;i<(size_t)n;i++) input[i]=(uint8_t)(hex_digit(hex[2*i])*16+hex_digit(hex[2*i+1]));
        } else if(strcmp(hex,"-")) return 93;
        BindCArg a={.kind=kind,.number=0,.data=present?input:NULL,.size=(size_t)n,.handle=NULL};
        Params x;
        x.n=99;
        for(size_t i=0;i<32;i++) {
            Cell *c=&x.values[i];
            c->tag=(uint8_t)(31+i);
            c->bits=UINT64_C(0xA1B2C3D4E5F60708)+i;
            c->bytes=i%3?sentinel+i:NULL;
            c->size=900+i;
        }
        int status=params_decode(&a,&x);
        printf("%d %zu",status,x.n);
        for(size_t i=0;i<32;i++) {
            const Cell*c=&x.values[i];
            int region=-1;size_t offset=0;
            if(c->bytes==NULL)region=0;
            else {
                if(present)for(size_t k=0;k<=n;k++)if(c->bytes==input+k){region=1;offset=k;break;}
                if(region<0)for(size_t k=0;k<32;k++)if(c->bytes==sentinel+k){region=2;offset=k;break;}
            }
            if(region<0)return 94;
            printf(" %u %llu %d %zu %zu",(unsigned)c->tag,(unsigned long long)c->bits,region,offset,c->size);
        }
        puts("");
    }
    return feof(stdin)?0:95;
}
