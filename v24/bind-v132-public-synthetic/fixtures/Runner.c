#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>
#include <stddef.h>
#include <string.h>
/* The two authored source functions link against the exact original libz.a.
   Only valid synthetic in-process bounded buffers; never arbitrary addresses. */
extern unsigned long frame_crc(unsigned long, const unsigned char*, unsigned int, const unsigned char*, unsigned int);
extern unsigned long frame_crc_edited(unsigned long, const unsigned char*, unsigned int, const unsigned char*, unsigned int);
static int digit(char c) {
    if (c >= '0' && c <= '9') return c-'0';
    if (c >= 'a' && c <= 'f') return c-'a'+10;
    return -1;
}
int main(void) {
    uint64_t seed;
    unsigned int lo,ll,ro,rl;
    char text[2049];
    while (scanf("%" SCNu64 " %2048s %u %u %u %u",&seed,text,&lo,&ll,&ro,&rl)==6) {
        unsigned char buf[1025] = {0}; /* nonnull even for logical zero-length span */
        size_t n = strcmp(text,"-")==0 ? 0 : strlen(text)/2;
        if (seed > UINT32_MAX || n>1024 || (strcmp(text,"-")!=0 && strlen(text)%2)) return 2;
        if (lo>n || ll>n-lo || ro>n || rl>n-ro) return 3;
        for (size_t i=0; i<n; i++){int a=digit(text[2*i]),b=digit(text[2*i+1]);if (a<0 || b<0) return 4;buf[i]=(unsigned char)(16*a+b);}
        unsigned long original=frame_crc((unsigned long)seed,buf+lo,ll,buf+ro,rl);
        unsigned long edited=frame_crc_edited((unsigned long)seed,buf+lo,ll,buf+ro,rl);
        printf("%lu %lu\n",original,edited);
    }
    return ferror(stdin)?5:0;
}
